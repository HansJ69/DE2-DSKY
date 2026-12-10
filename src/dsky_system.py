"""
dsky_system.py — Systemova vrstva (OS / Executive) pro Apollo DSKY.
Ridi stavovy automat vstupu (VERB, NOUN, PROG, R1-R3 v DEC i OCT),
vlastnictvi displeje (KEY REL), Lamp Test (V35), prepinani programu (V37),
zobrazovani a monitorovani (V01-V07, V11-V17), ridici Verby (V27, V32-V36)
a globalni senzorove Nouny (N50-N91).
"""

import math
import time
import hw_config as hw_cfg
import sys_config as sys_cfg
from dsky_keypad import EventType
from programs import PROGRAM_CLASSES


class DSKYSystem:
    """Hlavni ridici vrstva nad DSKY_HAL."""

    def __init__(self, hal, program_classes=None):
        self.hal = hal
        self._program_classes = program_classes if program_classes is not None else PROGRAM_CLASSES
        self._boot_ms = time.ticks_ms()

        self._state = sys_cfg.STATE_IDLE
        self._active_prog = None
        self._active_prog_id = None

        self._boot_ms = time.ticks_ms()
        self._prog_start_ms = self._boot_ms

        # Aktualni logicke hodnoty registru VERB a NOUN
        self._current_verb = None
        self._current_noun = None

        # Buffery pro postupne zadavani z klavesnice
        self._entry_digits = ""
        self._data_target_regs = ()
        self._data_step_idx = 0
        self._data_reg_sign = None
        self._data_reg_mode = None
        self._data_collected_vals = {}
        self._data_collected_modes = {}

        # Kontinualni monitorovani V11-V17
        self._monitor_noun = None
        self._monitor_mode = sys_cfg.MODE_DEC
        self._monitor_regs = (1, 2, 3)
        self._last_monitor_ms = hw_cfg.TIME_ZERO_MS

        # Vlastnictvi displeje a cekajici vystup programu (KEY REL)
        self._pending_registers = None
        self._key_rel_active = False

        # Zaloha displeje pro V35 Lamp Test
        self._lamp_test_end_ms = None
        self._display_snapshot = None

        # Spusteni vychoziho programu P00
        self.switch_program(sys_cfg.DEFAULT_PROG_ID)

    # -------------------------------------------------------------------------
    # Hlavni servisni smycka systemu
    # -------------------------------------------------------------------------
    def update(self):
        """Volejte v kazdem pruchodu hlavni smycky (neblokujici)."""
        self.hal.update()
        now_ms = time.ticks_ms()

        # 1. Kontrola ukonceni V35 Lamp Test
        if self._state == sys_cfg.STATE_LAMP_TEST:
            if self._lamp_test_end_ms is not None and time.ticks_diff(now_ms, self._lamp_test_end_ms) >= hw_cfg.TIME_ZERO_MS:
                self._end_lamp_test()
            else:
                for ev in self.hal.get_key_events():
                    if ev.event_type == EventType.KEY_DOWN and self._norm_key(ev.key) == sys_cfg.KEY_RSET:
                        self._end_lamp_test()
                return

        # 2. Zpracovani stisknutych klaves (KEY_DOWN)
        for ev in self.hal.get_key_events():
            if ev.event_type == EventType.KEY_DOWN:
                self._handle_key(self._norm_key(ev.key))

        # 3. Periodicke obnovovani pro V11-V17 (Monitor)
        if self._monitor_noun is not None and self._active_prog is not None:
            if time.ticks_diff(now_ms, self._last_monitor_ms) >= sys_cfg.MONITOR_PERIOD_MS:
                self._last_monitor_ms = now_ms
                self._refresh_monitored_noun()

        # 4. Beh aktivniho programu na pozadi
        if self._active_prog is not None:
            self._active_prog.update(now_ms)

    # -------------------------------------------------------------------------
    # Normalizace nazvu klaves, kontrolek a indikatoru registru
    # -------------------------------------------------------------------------
    @staticmethod
    def _norm_key(key):
        if key is None:
            return ""
        norm = str(key).strip().upper().replace("_", " ")
        aliases = {
            "PLUS": sys_cfg.KEY_PLUS,
            "MINUS": sys_cfg.KEY_MINUS,
            "KEYREL": sys_cfg.KEY_KEY_REL,
        }
        return aliases.get(norm, norm)

    def _get_alarm(self, name):
        if name in self.hal.alarms:
            return self.hal.alarms[name]
        alt = name.replace(" ", "_")
        return self.hal.alarms.get(alt)

    def set_alarm(self, name, state, blink_period_ms=None):
        """Nastavi stav nebo blikani libovolne kontrolky na panelu."""
        alarm = self._get_alarm(name)
        if alarm is None:
            return
        if not state:
            alarm.off()
        elif blink_period_ms is not None:
            alarm.blink(period_ms=blink_period_ms)
        else:
            alarm.on()

    def _set_default_indicators(self):
        """Nastavi vychozi trvale sviceni popisku PROG/VERB/NOUN a car R1-R3."""
        self.hal.prog.indicator.stop_blink(final_state=True)
        self.hal.verb.indicator.stop_blink(final_state=True)
        self.hal.noun.indicator.stop_blink(final_state=True)
        self.hal.r1.indicator.stop_blink(final_state=True)
        self.hal.r2.indicator.stop_blink(final_state=True)
        self.hal.r3.indicator.stop_blink(final_state=True)

    def trigger_prog_alarm(self):
        """Rozsviti kontrolku PROG (chyba programu nebo odpojeny senzor)."""
        self.set_alarm(sys_cfg.ALARM_PROG, True)

    def _pulse_comp_acty(self):
        self.hal.comp_acty.on(duration_ms=sys_cfg.COMP_ACTY_PULSE_MS)

    # -------------------------------------------------------------------------
    # Sprava a prepinani uzivatelskych programu (V37)
    # -------------------------------------------------------------------------
    def switch_program(self, prog_id):
        """Ukonci stavajici program a spusti novy program dle PROG_ID."""
        prog_id = int(prog_id)
        if prog_id not in self._program_classes:
            self._trigger_opr_err()
            return False

        if self._active_prog is not None:
            self._active_prog.on_stop()

        self._active_prog_id = prog_id
        self._prog_start_ms = time.ticks_ms()
        self.hal.prog.set_value(prog_id, leading_zeros=True)
        
        self._stop_monitor()
        self._pending_registers = None
        self._set_key_rel(False)

        self._active_prog_id = prog_id
        self.hal.prog.set_value(prog_id, leading_zeros=True)
        self.clear_registers()
        self._set_default_indicators()

        prog_cls = self._program_classes[prog_id]
        self._active_prog = prog_cls(self, self.hal)
        self._state = sys_cfg.STATE_IDLE
        self._pulse_comp_acty()
        self._active_prog.on_start()
        return True

    # -------------------------------------------------------------------------
    # Vlastnictvi displeje, zapis do R1-R3 a KEY REL
    # -------------------------------------------------------------------------
    def _is_operator_typing(self):
        return self._state in (
            sys_cfg.STATE_ENTER_VERB,
            sys_cfg.STATE_ENTER_NOUN,
            sys_cfg.STATE_ENTER_PROG,
            sys_cfg.STATE_ENTER_DATA,
        )

    def _set_key_rel(self, active):
        self._key_rel_active = bool(active)
        if self._key_rel_active:
            self.set_alarm(sys_cfg.ALARM_KEY_REL, True, blink_period_ms=sys_cfg.KEY_REL_FLASH_PERIOD_MS)
        else:
            self.set_alarm(sys_cfg.ALARM_KEY_REL, False)

    def _render_register_tuple(self, values_tuple):
        """Vykresli 3prvkovou n-tici hodnot do R1, R2, R3."""
        regs = (self.hal.r1, self.hal.r2, self.hal.r3)
        for idx, reg in enumerate(regs):
            item = values_tuple[idx] if idx < len(values_tuple) else None
            if item is None:
                reg.clear(keep_indicator=True)
            elif isinstance(item, tuple):
                if len(item) == 2:
                    tag, raw_val = item
                    if tag == sys_cfg.MODE_OCT and isinstance(raw_val, (int, float)):
                        reg.set_octal(int(raw_val) & hw_cfg.OCTAL_MAX, leading_zeros=True)
                    elif tag == "DP_NEG_ZERO":
                        reg.set_value(0, leading_zeros=True, show_plus=False)
                        reg.set_sign(hw_cfg.SIGN_MINUS)
            elif isinstance(item, (int, float)):
                reg.set_value(int(item), leading_zeros=True, show_plus=True)

    def show_registers(self, r1=None, r2=None, r3=None):
        """Bezpecne zobrazi hodnoty v R1-R3. Pokud operator prave pise, blika KEY REL."""
        payload = (r1, r2, r3)
        if self._is_operator_typing():
            self._pending_registers = payload
            self._set_key_rel(True)
            return False

        self._pending_registers = None
        self._render_register_tuple(payload)
        return True

    def clear_registers(self):
        """Zhasne registry R1, R2 a R3."""
        self.show_registers(None, None, None)

    # -------------------------------------------------------------------------
    # Cteni a zapis NOUNu (programove + vestavene senzorove N50-N91)
    # -------------------------------------------------------------------------
    def _is_noun_readable(self, noun):
        if self._active_prog is not None and noun in self._active_prog.READABLE_NOUNS:
            return True
        return noun in sys_cfg.BUILTIN_READABLE_NOUNS

    def _read_any_noun(self, noun):
        if self._active_prog is not None and noun in self._active_prog.READABLE_NOUNS:
            return self._active_prog.read_noun(noun)
        if noun in sys_cfg.BUILTIN_READABLE_NOUNS:
            return self._read_builtin_noun(noun)
        return None

    def _get_allowed_write_verbs(self, noun):
        if self._active_prog is not None and noun in self._active_prog.WRITABLE_NOUNS:
            return self._active_prog.WRITABLE_NOUNS[noun]
        return sys_cfg.BUILTIN_WRITABLE_NOUNS.get(noun, ())

    def _write_any_noun(self, noun, values, modes):
        if self._active_prog is not None and noun in self._active_prog.WRITABLE_NOUNS:
            return self._active_prog.write_noun(noun, values, modes)
        if noun in sys_cfg.BUILTIN_WRITABLE_NOUNS:
            return self._write_builtin_noun(noun, values, modes)
        return False

    @staticmethod
    def _ticks_to_hms(start_ms):
        """Prevede uplynuly cas od start_ms na trojici (hodiny, minuty, sekundy)."""
        total_sec = max(0, time.ticks_diff(time.ticks_ms(), start_ms) // 1000)
        hours = min(hw_cfg.DATA_REG_MAX, total_sec // 3600)
        mins = (total_sec % 3600) // 60
        secs = total_sec % 60
        return (hours, mins, secs)

    def _read_builtin_noun(self, noun):
        """Obsluha vestavenych systemovych a senzorovych NOUNu (N50-N91)."""
        # N50: Stav hardwaru a senzoru
        if noun == sys_cfg.NOUN_SYS_HW_STATUS:
            hw_mask = (
                (1 if self.hal.htu is not None else 0)
                | (2 if self.hal.mpu is not None else 0)
                | (4 if self.hal.mag is not None else 0)
            )
            gps = self.hal.gps.get_all()
            return (
                (sys_cfg.MODE_OCT, hw_mask),
                1 if gps["has_fix"] else 0,
                int(gps["satellites"]),
            )

        # N51: Jas okruhu (DISPLAY, ALARM, KEYBOARD)
        if noun == sys_cfg.NOUN_SYS_BRIGHTNESS:
            return (
                self.hal.get_brightness(hw_cfg.CHANNEL_DISPLAY),
                self.hal.get_brightness(hw_cfg.CHANNEL_ALARM),
                self.hal.get_brightness(hw_cfg.CHANNEL_KEYBOARD),
            )

        # N52: Uptime od startu Pica (hodiny, minuty, sekundy)
        if noun == sys_cfg.NOUN_SYS_UPTIME:
            return self._ticks_to_hms(self._boot_ms)

        # N53: Doba behu aktualniho programu (hodiny, minuty, sekundy)
        if noun == sys_cfg.NOUN_SYS_PROG_UPTIME:
            return self._ticks_to_hms(self._prog_start_ms)

        # N60-N65: GPS NEO-6M
        if 60 <= noun <= 65:
            gps = self.hal.gps.get_all()
            has_fix = gps["has_fix"]

            if noun == sys_cfg.NOUN_GPS_POS:
                if not has_fix:
                    return (0, 0, 0)
                lat = int(round((gps["lat"] or 0.0) * 100))
                lon = int(round((gps["lon"] or 0.0) * 100))
                alt = int(round(gps["alt_m"] or 0.0))
                return (lat, lon, alt)

            if noun == sys_cfg.NOUN_GPS_LAT_DP:
                if not has_fix or gps["lat"] is None:
                    return (0, 0, int(gps["satellites"]))
                return (int(round(gps["lat"] * 100000)), None, int(gps["satellites"]))

            if noun == sys_cfg.NOUN_GPS_LON_DP:
                if not has_fix or gps["lon"] is None:
                    return (0, 0, int(gps["satellites"]))
                return (int(round(gps["lon"] * 100000)), None, int(gps["satellites"]))

            if noun == sys_cfg.NOUN_GPS_MOTION:
                if not has_fix:
                    return (0, 0, 0)
                spd = int(round((gps["speed_kmh"] or 0.0) * 10))
                crs = int(round((gps["course_deg"] or 0.0) * 10))
                alt = int(round(gps["alt_m"] or 0.0))
                return (spd, crs, alt)

            if noun == sys_cfg.NOUN_GPS_TIME:
                t_str = gps["utc_time"]
                if not t_str or len(t_str) < 6:
                    return (0, 0, 0)
                try:
                    return (int(t_str[0:2]), int(t_str[2:4]), int(t_str[4:6]))
                except ValueError:
                    return (0, 0, 0)

            if noun == sys_cfg.NOUN_GPS_DATE:
                d_str = gps["utc_date"]
                if not d_str or len(d_str) < 6:
                    return (0, 0, 0)
                try:
                    return (int(d_str[0:2]), int(d_str[2:4]), 2000 + int(d_str[4:6]))
                except ValueError:
                    return (0, 0, 0)

        # N70-N71: Teplomer a vlhkomer HTU21D
        if noun == sys_cfg.NOUN_HTU_ENV:
            if self.hal.htu is None:
                return None
            if not self.hal.htu.is_ready():
                return (0, 0, None)
            temp_c = int(round((self.hal.htu.get_temp() or 0.0) * 100))
            hum_rh = int(round((self.hal.htu.get_humidity() or 0.0) * 100))
            mpu_t = int(round(self.hal.mpu.get_temp() * 100)) if self.hal.mpu is not None else None
            return (temp_c, hum_rh, mpu_t)

        if noun == sys_cfg.NOUN_HTU_RAW:
            if self.hal.htu is None:
                return None
            raw = self.hal.htu.get_raw()
            return (
                raw["temp_raw"] or 0,
                raw["humidity_raw"] or 0,
                1 if self.hal.htu.is_ready() else 0,
            )

        # N80-N82: Akcelerometr a gyroskop MPU-6050
        if noun == sys_cfg.NOUN_MPU_ACCEL:
            if self.hal.mpu is None:
                return None
            ax, ay, az = self.hal.mpu.get_accel()
            return (int(round(ax * 1000)), int(round(ay * 1000)), int(round(az * 1000)))

        if noun == sys_cfg.NOUN_MPU_GYRO:
            if self.hal.mpu is None:
                return None
            gx, gy, gz = self.hal.mpu.get_gyro()
            return (int(round(gx * 10)), int(round(gy * 10)), int(round(gz * 10)))

        if noun == sys_cfg.NOUN_MPU_TOTAL:
            if self.hal.mpu is None:
                return None
            ax, ay, az = self.hal.mpu.get_accel()
            gx, gy, gz = self.hal.mpu.get_gyro()
            acc_tot = math.sqrt(ax * ax + ay * ay + az * az)
            gyro_tot = math.sqrt(gx * gx + gy * gy + gz * gz)
            return (
                int(round(acc_tot * 1000)),
                int(round(self.hal.mpu.get_temp() * 100)),
                int(round(gyro_tot * 10)),
            )

        # N90-N91: Magnetometr QMC5883P
        if noun == sys_cfg.NOUN_MAG_XYZ:
            if self.hal.mag is None:
                return None
            mx, my, mz = self.hal.mag.get_mag()
            return (int(round(mx * 10)), int(round(my * 10)), int(round(mz * 10)))

        if noun == sys_cfg.NOUN_MAG_HEADING:
            if self.hal.mag is None:
                return None
            mx, my, mz = self.hal.mag.get_mag()
            heading_deg = (math.degrees(math.atan2(my, mx)) + 360.0) % 360.0
            mag_tot = math.sqrt(mx * mx + my * my + mz * mz)
            raw_x = self.hal.mag.get_raw()[0]
            return (
                int(round(heading_deg * 10)) % 3600,
                int(round(mag_tot * 10)),
                raw_x,
            )

        return None

    def _write_builtin_noun(self, noun, values, modes):
        """Umoznuje nastavovat jas displeje (N51) pres V21-V25."""
        if noun == sys_cfg.NOUN_SYS_BRIGHTNESS:
            channels = (
                (1, hw_cfg.CHANNEL_DISPLAY),
                (2, hw_cfg.CHANNEL_ALARM),
                (3, hw_cfg.CHANNEL_KEYBOARD),
            )
            for reg_idx, ch_name in channels:
                if reg_idx in values:
                    val = values[reg_idx]
                    if val < hw_cfg.BRIGHTNESS_MIN_PERCENT or val > hw_cfg.BRIGHTNESS_MAX_PERCENT:
                        return False
            for reg_idx, ch_name in channels:
                if reg_idx in values:
                    self.hal.set_brightness(ch_name, values[reg_idx])
            return True
        return False

    # -------------------------------------------------------------------------
    # Formatovani vystupu pro V01-V07 a V11-V17 (DEC, OCT, Double Precision)
    # -------------------------------------------------------------------------
    @staticmethod
    def _extract_int(val):
        """Bezpecne vytahne int z cisla nebo z ('OCT', int) n-tice."""
        if val is None:
            return None
        if isinstance(val, tuple):
            if len(val) == 2 and isinstance(val[1], (int, float)):
                return int(val[1])
            return None
        if isinstance(val, (int, float)):
            return int(val)
        return None

    @staticmethod
    def _format_noun_payload(data, mode, target_regs):
        if data is None:
            return None

        r1 = data[0] if len(data) > 0 else None
        r2 = data[1] if len(data) > 1 else None
        r3 = data[2] if len(data) > 2 else None

        # Rezim DEC (V06 / V16)
        if mode == sys_cfg.MODE_DEC:
            if isinstance(r1, int) and abs(r1) > hw_cfg.DATA_REG_MAX and r2 is None:
                return DSKYSystem._split_dp_value(r1)
            return (r1, r2, r3)

        # Rezim OCT (V01-V05 / V11-V15)
        if mode == sys_cfg.MODE_OCT:
            oct_vals = [
                (sys_cfg.MODE_OCT, num & hw_cfg.OCTAL_MAX) if num is not None else None
                for num in (
                    DSKYSystem._extract_int(r1) if 1 in target_regs else None,
                    DSKYSystem._extract_int(r2) if 2 in target_regs else None,
                    DSKYSystem._extract_int(r3) if 3 in target_regs else None,
                )
            ]
            return (oct_vals[0], oct_vals[1], oct_vals[2])

        # Rezim Double Precision DEC (V07 / V17) v R1 a R2
        if mode == sys_cfg.MODE_DP:
            val1 = DSKYSystem._extract_int(r1)
            val2 = DSKYSystem._extract_int(r2)
            if val1 is None:
                return (None, None, None)
            if val2 is None or abs(val1) > hw_cfg.DATA_REG_MAX:
                return DSKYSystem._split_dp_value(val1)
            return (val1, val2, None)

        return (r1, r2, r3)

    @staticmethod
    def _split_dp_value(dp_val):
        """Rozdeli 10mistne cislo (-9999999999..+9999999999) na horni R1 a dolni R2."""
        val = int(dp_val)
        neg = val < 0
        abs_val = abs(val)
        hi = min(hw_cfg.DATA_REG_MAX, abs_val // 100000)
        lo = abs_val % 100000
        if neg:
            r1_item = ("DP_NEG_ZERO", 0) if hi == 0 else -hi
            r2_item = ("DP_NEG_ZERO", 0) if lo == 0 else -lo
            return (r1_item, r2_item, None)
        return (hi, lo, None)

    def show_noun(self, noun, verb=sys_cfg.VERB_DISPLAY_DEC):
        """Programove vyvola jednorazove zobrazeni Noun (V01-V07)."""
        noun = int(noun)
        verb = int(verb)
        if verb not in sys_cfg.DISPLAY_VERBS_SPEC or not self._is_noun_readable(noun):
            self._trigger_opr_err()
            return False

        mode, target_regs = sys_cfg.DISPLAY_VERBS_SPEC[verb]
        self._stop_monitor()
        self._current_verb = verb
        self._current_noun = noun
        self.hal.verb.set_value(self._current_verb, leading_zeros=True)
        self.hal.noun.set_value(self._current_noun, leading_zeros=True)

        raw_data = self._read_any_noun(noun)
        formatted = self._format_noun_payload(raw_data, mode, target_regs)
        if formatted is None:
            self.trigger_prog_alarm()
            return False

        self._pulse_comp_acty()
        self.show_registers(*formatted)
        return True

    def start_monitor(self, noun, verb=sys_cfg.VERB_MONITOR_DEC):
        """Programove spusti kontinualni zive monitorovani Noun (V11-V17)."""
        noun = int(noun)
        verb = int(verb)
        if verb not in sys_cfg.MONITOR_VERBS_SPEC or not self._is_noun_readable(noun):
            self._trigger_opr_err()
            return False

        mode, target_regs = sys_cfg.MONITOR_VERBS_SPEC[verb]
        self._current_verb = verb
        self._current_noun = noun
        self.hal.verb.set_value(self._current_verb, leading_zeros=True)
        self.hal.noun.set_value(self._current_noun, leading_zeros=True)

        self._monitor_noun = noun
        self._monitor_mode = mode
        self._monitor_regs = target_regs
        self._last_monitor_ms = time.ticks_ms()
        return self._refresh_monitored_noun()

    def _stop_monitor(self):
        self._monitor_noun = None

    def _refresh_monitored_noun(self):
        if self._monitor_noun is None:
            return False
        raw_data = self._read_any_noun(self._monitor_noun)
        formatted = self._format_noun_payload(raw_data, self._monitor_mode, self._monitor_regs)
        if formatted is None:
            self.trigger_prog_alarm()
            return False
        self._pulse_comp_acty()
        self.show_registers(*formatted)
        return True

    def request_input(self, verb, noun):
        """Umozni programu vyvolat blikajici zadavani dat (V21-V25) pro dany Noun."""
        verb = int(verb)
        noun = int(noun)
        if verb not in sys_cfg.LOAD_VERBS_REGISTERS:
            self._trigger_opr_err()
            return False
        allowed_verbs = self._get_allowed_write_verbs(noun)
        if verb not in allowed_verbs:
            self._trigger_opr_err()
            return False

        self._stop_monitor()
        self._current_verb = verb
        self._current_noun = noun
        self.hal.verb.set_value(verb, leading_zeros=True)
        self.hal.noun.set_value(noun, leading_zeros=True)
        self._begin_data_entry(sys_cfg.LOAD_VERBS_REGISTERS[verb])
        return True

    # -------------------------------------------------------------------------
    # Stavovy automat zpracovani klaves
    # -------------------------------------------------------------------------
    def _trigger_opr_err(self):
        """Aktivuje chybu operatora (blika OPR ERR) a zastavi blikani V/N."""
        self._state = sys_cfg.STATE_ERROR
        self._entry_digits = ""
        self.hal.verb.stop_blink()
        self.hal.noun.stop_blink()
        self._set_default_indicators()
        self.set_alarm(sys_cfg.ALARM_OPR_ERR, True, blink_period_ms=sys_cfg.ERR_FLASH_PERIOD_MS)

    def _handle_reset(self):
        """Obsluha RSET: zhasne OPR ERR / PROG a vrati parser do IDLE."""
        for alarm_name in sys_cfg.RESETTABLE_ALARMS:
            self.set_alarm(alarm_name, False)

        self.hal.verb.stop_blink()
        self.hal.noun.stop_blink()
        self._set_default_indicators()

        if self._current_verb is not None:
            self.hal.verb.set_value(self._current_verb, leading_zeros=True)
        else:
            self.hal.verb.clear(keep_indicator=True)

        if self._current_noun is not None:
            self.hal.noun.set_value(self._current_noun, leading_zeros=True)
        else:
            self.hal.noun.clear(keep_indicator=True)

        self._entry_digits = ""
        self._state = sys_cfg.STATE_IDLE

        if self._pending_registers is not None and not self._key_rel_active:
            self._render_register_tuple(self._pending_registers)
            self._pending_registers = None

        if self._active_prog is not None:
            self._active_prog.on_reset()

    def _handle_key_release(self):
        """Obsluha KEY REL: uvolni displej zpet bezicimu programu."""
        if self._is_operator_typing():
            self.hal.verb.stop_blink()
            self.hal.noun.stop_blink()
            self._set_default_indicators()
            if self._current_verb is not None:
                self.hal.verb.set_value(self._current_verb, leading_zeros=True)
            if self._current_noun is not None:
                self.hal.noun.set_value(self._current_noun, leading_zeros=True)
            self._entry_digits = ""
            self._state = sys_cfg.STATE_IDLE

        self._set_key_rel(False)
        if self._pending_registers is not None:
            self._render_register_tuple(self._pending_registers)
            self._pending_registers = None

    def _enter_verb_mode(self):
        self._state = sys_cfg.STATE_ENTER_VERB
        self._entry_digits = ""
        self.hal.verb.stop_blink()
        self.hal.noun.stop_blink()
        self._set_default_indicators()
        self.hal.verb.clear(keep_indicator=True)
        self.hal.verb.indicator.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)

    def _enter_noun_mode(self):
        self._state = sys_cfg.STATE_ENTER_NOUN
        self._entry_digits = ""
        self.hal.verb.stop_blink()
        self.hal.noun.stop_blink()
        self._set_default_indicators()
        self.hal.noun.clear(keep_indicator=True)
        self.hal.noun.indicator.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)

    def _handle_key(self, key):
        if key == sys_cfg.KEY_RSET:
            self._handle_reset()
            return

        if self._state == sys_cfg.STATE_ERROR:
            return

        if key == sys_cfg.KEY_KEY_REL and (self._key_rel_active or self._is_operator_typing()):
            self._handle_key_release()
            return

        if key == sys_cfg.KEY_VERB:
            self._enter_verb_mode()
            return

        if key == sys_cfg.KEY_NOUN:
            if self._state == sys_cfg.STATE_ENTER_VERB and len(self._entry_digits) == sys_cfg.VN_ENTRY_DIGITS:
                self._current_verb = int(self._entry_digits)
                self.hal.verb.set_value(self._current_verb, leading_zeros=True)
            self._enter_noun_mode()
            return

        if self._state == sys_cfg.STATE_IDLE:
            self._handle_idle_key(key)
        elif self._state == sys_cfg.STATE_ENTER_VERB:
            self._handle_vn_digit_key(key, is_verb=True)
        elif self._state == sys_cfg.STATE_ENTER_NOUN:
            self._handle_vn_digit_key(key, is_verb=False)
        elif self._state == sys_cfg.STATE_ENTER_PROG:
            self._handle_prog_entry_key(key)
        elif self._state == sys_cfg.STATE_ENTER_DATA:
            self._handle_data_entry_key(key)

    def _handle_idle_key(self, key):
        """Ve stavu IDLE posila klavesy nejprve aktivnimu programu pres on_key()."""
        if self._active_prog is not None:
            if self._active_prog.on_key(key):
                return

        if key == sys_cfg.KEY_PRO:
            if self._active_prog is not None:
                self._active_prog.on_proceed()
            return

        if key == sys_cfg.KEY_KEY_REL:
            self._handle_key_release()
            return

        if key in (sys_cfg.KEY_CLR, sys_cfg.KEY_ENTR):
            return

        self._trigger_opr_err()

    def _handle_vn_digit_key(self, key, is_verb):
        target_reg = self.hal.verb if is_verb else self.hal.noun

        if key in sys_cfg.DEC_DIGIT_CHARS:
            if len(self._entry_digits) >= sys_cfg.VN_ENTRY_DIGITS:
                self._trigger_opr_err()
                return
            self._entry_digits += key
            target_reg.set_text(self._entry_digits)
            return

        if key == sys_cfg.KEY_CLR:
            self._entry_digits = ""
            target_reg.clear(keep_indicator=True)
            return

        if key == sys_cfg.KEY_ENTR:
            if len(self._entry_digits) != sys_cfg.VN_ENTRY_DIGITS:
                self._trigger_opr_err()
                return
            val = int(self._entry_digits)
            if is_verb:
                self._current_verb = val
                self.hal.verb.set_value(val, leading_zeros=True)
            else:
                self._current_noun = val
                self.hal.noun.set_value(val, leading_zeros=True)

            self._set_default_indicators()
            self._entry_digits = ""
            self._state = sys_cfg.STATE_IDLE
            self._execute_command()
            return

        self._trigger_opr_err()

    # -------------------------------------------------------------------------
    # Vykonani prikazu (VERB, NOUN)
    # -------------------------------------------------------------------------
    def _execute_command(self):
        verb = self._current_verb
        noun = self._current_noun

        if verb is None:
            self._trigger_opr_err()
            return

        # V01 - V07: Jednorazove zobrazeni dat (OCT, DEC, DP)
        if verb in sys_cfg.DISPLAY_VERBS_SPEC:
            if noun is None:
                self._trigger_opr_err()
                return
            self.show_noun(noun, verb=verb)
            return

        # V11 - V17: Kontinualni monitorovani dat (OCT, DEC, DP)
        if verb in sys_cfg.MONITOR_VERBS_SPEC:
            if noun is None:
                self._trigger_opr_err()
                return
            self.start_monitor(noun, verb=verb)
            return

        # V21 - V25: Zadani dat do registru
        if verb in sys_cfg.LOAD_VERBS_REGISTERS:
            if noun is None:
                self._trigger_opr_err()
                return
            allowed_verbs = self._get_allowed_write_verbs(noun)
            if verb not in allowed_verbs:
                self._trigger_opr_err()
                return
            self._stop_monitor()
            self._begin_data_entry(sys_cfg.LOAD_VERBS_REGISTERS[verb])
            return

        # V27: Fixed Memory (kontrola ROM / verze firmwaru)
        if verb == sys_cfg.VERB_FIXED_MEM:
            self._stop_monitor()
            self._pulse_comp_acty()
            prog_id = self._active_prog_id if self._active_prog_id is not None else 0
            prog_count = len(self._program_classes)
            self.show_registers(prog_id, prog_count, (sys_cfg.MODE_OCT, sys_cfg.ROM_VERSION_OCT))
            return

        # V32: Recycle Program (navrat na zacatek kroku programu)
        if verb == sys_cfg.VERB_RECYCLE:
            self._stop_monitor()
            self._pulse_comp_acty()
            if self._active_prog is not None:
                self._active_prog.on_recycle()
            return

        # V33: Proceed (pokracovat bez zadavani dat)
        if verb == sys_cfg.VERB_PROCEED:
            self._pulse_comp_acty()
            if self._active_prog is not None:
                self._active_prog.on_proceed()
            return

        # V34: Terminate (ukoncit aktualni operaci / monitoring)
        if verb == sys_cfg.VERB_TERMINATE:
            self._stop_monitor()
            self._pending_registers = None
            self._set_key_rel(False)
            self._current_noun = None
            self.hal.noun.clear(keep_indicator=True)
            self.clear_registers()
            self._pulse_comp_acty()
            if self._active_prog is not None:
                self._active_prog.on_terminate()
            return

        # V35: Lamp Test
        if verb == sys_cfg.VERB_LAMP_TEST:
            self._start_lamp_test()
            return

        # V36: Fresh Start (mekky restart systemu do vychoziho P00)
        if verb == sys_cfg.VERB_FRESH_START:
            self._fresh_start()
            return

        # V37: Zmena programu (podpora V37 ENTR i zkratky V37 Nxx ENTR)
        if verb == sys_cfg.VERB_CHANGE_PROG:
            if noun is not None:
                target_prog = noun
                self._current_noun = None
                self.hal.noun.clear(keep_indicator=True)
                self.switch_program(target_prog)
            else:
                self._state = sys_cfg.STATE_ENTER_PROG
                self._entry_digits = ""
                self.hal.noun.clear(keep_indicator=True)
                self.hal.verb.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)
                self.hal.noun.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)
                self.hal.prog.indicator.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)
                self.hal.noun.indicator.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)
            return

        # Vlastni Verb obsluhovany aktivnim programem
        if self._active_prog is not None:
            self._pulse_comp_acty()
            if self._active_prog.on_verb(verb, noun):
                self._flush_pending_if_unlocked()
                return

        self._trigger_opr_err()

    def _fresh_start(self):
        """V36: Provede mekky restart DSKY a spusti vychozi program P00."""
        self._stop_monitor()
        self._pending_registers = None
        self._set_key_rel(False)
        self._entry_digits = ""
        self._current_verb = None
        self._current_noun = None
        self.hal.clear_all()
        self.switch_program(sys_cfg.DEFAULT_PROG_ID)

    def _flush_pending_if_unlocked(self):
        if not self._is_operator_typing() and self._pending_registers is not None:
            self._set_key_rel(False)
            self._render_register_tuple(self._pending_registers)
            self._pending_registers = None

    # -------------------------------------------------------------------------
    # Dvoukrokove zadani cisla programu po V37 ENTR
    # -------------------------------------------------------------------------
    def _handle_prog_entry_key(self, key):
        if key in sys_cfg.DEC_DIGIT_CHARS:
            if len(self._entry_digits) >= sys_cfg.VN_ENTRY_DIGITS:
                self._trigger_opr_err()
                return
            self._entry_digits += key
            self.hal.noun.set_text(self._entry_digits)
            return

        if key == sys_cfg.KEY_CLR:
            self._entry_digits = ""
            self.hal.noun.clear(keep_indicator=True)
            return

        if key == sys_cfg.KEY_ENTR:
            if len(self._entry_digits) != sys_cfg.VN_ENTRY_DIGITS:
                self._trigger_opr_err()
                return
            target_prog = int(self._entry_digits)
            self._entry_digits = ""
            self.hal.verb.stop_blink()
            self.hal.noun.stop_blink()
            self._set_default_indicators()
            self.hal.noun.clear(keep_indicator=True)
            self._current_noun = None
            self.switch_program(target_prog)
            return

        self._trigger_opr_err()

    # -------------------------------------------------------------------------
    # Zadani dat do R1-R3 (autenticky DEC se znamenkem / OCT bez znamenka)
    # -------------------------------------------------------------------------
    def _get_data_reg_obj(self, reg_idx):
        if reg_idx == sys_cfg.REG_INDEX_R1:
            return self.hal.r1
        if reg_idx == sys_cfg.REG_INDEX_R2:
            return self.hal.r2
        return self.hal.r3

    def _begin_data_entry(self, target_regs):
        self._state = sys_cfg.STATE_ENTER_DATA
        self._data_target_regs = tuple(target_regs)
        self._data_step_idx = 0
        self._data_collected_vals = {}
        self._data_collected_modes = {}

        self.hal.verb.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)
        self.hal.noun.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)
        self._prepare_current_data_reg()

    def _prepare_current_data_reg(self):
        self._entry_digits = ""
        self._data_reg_sign = None
        self._data_reg_mode = None
        self._set_default_indicators()
        reg_idx = self._data_target_regs[self._data_step_idx]
        reg_obj = self._get_data_reg_obj(reg_idx)
        reg_obj.clear(keep_indicator=True)
        reg_obj.indicator.blink(period_ms=sys_cfg.VN_FLASH_PERIOD_MS)

    def _handle_data_entry_key(self, key):
        reg_idx = self._data_target_regs[self._data_step_idx]
        reg_obj = self._get_data_reg_obj(reg_idx)

        if key in (sys_cfg.KEY_PLUS, sys_cfg.KEY_MINUS):
            if self._data_reg_mode is not None or len(self._entry_digits) > 0:
                self._trigger_opr_err()
                return
            self._data_reg_mode = sys_cfg.MODE_DEC
            self._data_reg_sign = key
            reg_obj.set_raw_entry(self._data_reg_sign, self._entry_digits)
            return

        if key in sys_cfg.DEC_DIGIT_CHARS:
            if self._data_reg_mode is None:
                self._data_reg_mode = sys_cfg.MODE_OCT
                self._data_reg_sign = None

            if self._data_reg_mode == sys_cfg.MODE_OCT and key not in sys_cfg.OCT_DIGIT_CHARS:
                self._trigger_opr_err()
                return

            if len(self._entry_digits) >= sys_cfg.DATA_ENTRY_DIGITS:
                self._trigger_opr_err()
                return

            self._entry_digits += key
            reg_obj.set_raw_entry(self._data_reg_sign, self._entry_digits)
            return

        if key == sys_cfg.KEY_CLR:
            self._prepare_current_data_reg()
            return

        if key == sys_cfg.KEY_ENTR:
            if len(self._entry_digits) == 0:
                self._trigger_opr_err()
                return

            if self._data_reg_mode == sys_cfg.MODE_OCT:
                parsed_val = int(self._entry_digits, sys_cfg.RADIX_OCTAL)
                reg_obj.set_octal(parsed_val, leading_zeros=True)
            else:
                sign_str = self._data_reg_sign if self._data_reg_sign is not None else "+"
                signed_str = sign_str + self._entry_digits
                parsed_val = int(signed_str, sys_cfg.RADIX_DECIMAL)
                reg_obj.set_value(parsed_val, leading_zeros=True, show_plus=True)

            self._data_collected_vals[reg_idx] = parsed_val
            self._data_collected_modes[reg_idx] = self._data_reg_mode

            if self._data_step_idx + 1 < len(self._data_target_regs):
                self._data_step_idx += 1
                self._prepare_current_data_reg()
                return

            self.hal.verb.stop_blink()
            self.hal.noun.stop_blink()
            self._set_default_indicators()
            self._state = sys_cfg.STATE_IDLE
            self._pulse_comp_acty()

            ok = self._write_any_noun(
                self._current_noun,
                self._data_collected_vals,
                self._data_collected_modes,
            )
            if not ok:
                self._trigger_opr_err()
                return

            self._flush_pending_if_unlocked()
            return

        self._trigger_opr_err()

    # -------------------------------------------------------------------------
    # V35 Lamp Test se zalohou a obnovenim displeje
    # -------------------------------------------------------------------------
    def _capture_snapshot(self):
        return {
            "prog": self.hal.prog.get_value(),
            "verb": self.hal.verb.get_value(),
            "noun": self.hal.noun.get_value(),
            "prog_ind": self.hal.prog.indicator.get_state(),
            "verb_ind": self.hal.verb.indicator.get_state(),
            "noun_ind": self.hal.noun.indicator.get_state(),
            "r1": (self.hal.r1._sign, self.hal.r1.get_value(), self.hal.r1.indicator.get_state()),
            "r2": (self.hal.r2._sign, self.hal.r2.get_value(), self.hal.r2.indicator.get_state()),
            "r3": (self.hal.r3._sign, self.hal.r3.get_value(), self.hal.r3.indicator.get_state()),
            "alarms": {name: seg.get_state() for name, seg in self.hal.alarms.items()},
            "key_leds": {name: seg.get_state() for name, seg in self.hal.key_leds.items()},
            "onboard_led": self.hal.led.get_state(),
        }

    def _restore_snapshot(self, snap):
        self.hal.clear_all()
        self.hal.prog.set_value(snap["prog"], leading_zeros=True)
        self.hal.verb.set_value(snap["verb"], leading_zeros=True)
        self.hal.noun.set_value(snap["noun"], leading_zeros=True)

        self.hal.prog.set_indicator(snap["prog_ind"])
        self.hal.verb.set_indicator(snap["verb_ind"])
        self.hal.noun.set_indicator(snap["noun_ind"])

        for reg, key in ((self.hal.r1, "r1"), (self.hal.r2, "r2"), (self.hal.r3, "r3")):
            sign, val, ind = snap[key]
            if val is None:
                reg.clear(keep_indicator=True)
            elif sign is None:
                reg.set_octal(val, leading_zeros=True)
            else:
                reg.set_value(val, leading_zeros=True, show_plus=True)
            reg.set_indicator(ind)

        for name, state in snap["alarms"].items():
            if state and name in self.hal.alarms:
                self.hal.alarms[name].on()

        for name, state in snap["key_leds"].items():
            if state and name in self.hal.key_leds:
                self.hal.key_leds[name].on()

        self.hal.led.set(snap["onboard_led"])

    def _start_lamp_test(self):
        self._display_snapshot = self._capture_snapshot()
        self._state = sys_cfg.STATE_LAMP_TEST
        self._lamp_test_end_ms = time.ticks_add(time.ticks_ms(), sys_cfg.LAMP_TEST_DURATION_MS)
        self.hal.lamp_test(duration_ms=None)

    def _end_lamp_test(self):
        self._lamp_test_end_ms = None
        if self._display_snapshot is not None:
            self._restore_snapshot(self._display_snapshot)
            self._display_snapshot = None
        self._state = sys_cfg.STATE_IDLE