"""
dsky_system.py — Systemova vrstva (OS / Executive) pro Apollo DSKY.
Ridi stavovy automat vstupu (VERB, NOUN, PROG, R1-R3 v DEC i OCT),
vlastnictvi displeje (KEY REL), Lamp Test (V35), prepinani programu (V37),
monitorovani (V06/V16) a smerovani udalosti do aktivniho uzivatelskeho programu.
"""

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

        self._state = sys_cfg.STATE_IDLE
        self._active_prog = None
        self._active_prog_id = None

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

        # Kontinualni monitorovani V16
        self._monitor_noun = None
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
            if time.ticks_diff(now_ms, self._lamp_test_end_ms) >= hw_cfg.TIME_ZERO_MS:
                self._end_lamp_test()
            else:
                # Během Lamp Testu ignorujeme klavesnici kromě RSET
                for ev in self.hal.get_key_events():
                    if ev.event_type == EventType.KEY_DOWN and self._norm_key(ev.key) == sys_cfg.KEY_RSET:
                        self._end_lamp_test()
                return

        # 2. Zpracovani stisknutych klaves (KEY_DOWN)
        for ev in self.hal.get_key_events():
            if ev.event_type == EventType.KEY_DOWN:
                self._handle_key(self._norm_key(ev.key))

        # 3. Periodicke obnovovani pro V16 (Monitor Decimal)
        if self._monitor_noun is not None and self._active_prog is not None:
            if time.ticks_diff(now_ms, self._last_monitor_ms) >= sys_cfg.MONITOR_PERIOD_MS:
                self._last_monitor_ms = now_ms
                self._refresh_monitored_noun()

        # 4. Beh aktivniho programu na pozadi
        if self._active_prog is not None:
            self._active_prog.update(now_ms)

    # -------------------------------------------------------------------------
    # Normalizace nazvu klaves a kontrolek
    # -------------------------------------------------------------------------
    @staticmethod
    def _norm_key(key):
        if key is None:
            return ""
        return str(key).strip().upper().replace("_", " ")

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

        self._stop_monitor()
        self._pending_registers = None
        self._set_key_rel(False)

        self._active_prog_id = prog_id
        self.hal.prog.set_value(prog_id, leading_zeros=True)
        self.clear_registers()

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
            elif isinstance(item, tuple) and len(item) == 2 and item[0] == sys_cfg.MODE_OCT:
                reg.set_octal(item[1], leading_zeros=True)
            else:
                reg.set_value(int(item), leading_zeros=True, show_plus=True)

    def show_registers(self, r1=None, r2=None, r3=None):
        """Bezpecne zobrazi hodnoty v R1-R3. Pokud operátor prave pise, blika KEY REL."""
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

    def show_noun(self, noun):
        """Programem vyvolane V06 (jednorazove zobrazeni Noun)."""
        noun = int(noun)
        if self._active_prog is None or noun not in self._active_prog.READABLE_NOUNS:
            self._trigger_opr_err()
            return False

        self._stop_monitor()
        self._current_verb = sys_cfg.VERB_DISPLAY_DEC
        self._current_noun = noun
        self.hal.verb.set_value(self._current_verb, leading_zeros=True)
        self.hal.noun.set_value(self._current_noun, leading_zeros=True)

        data = self._active_prog.read_noun(noun)
        if data is None:
            self.trigger_prog_alarm()
            return False

        self._pulse_comp_acty()
        self.show_registers(*data)
        return True

    def start_monitor(self, noun):
        """Programem vyvolane V16 (kontinualni zive monitorovani Noun)."""
        noun = int(noun)
        if self._active_prog is None or noun not in self._active_prog.READABLE_NOUNS:
            self._trigger_opr_err()
            return False

        self._current_verb = sys_cfg.VERB_MONITOR_DEC
        self._current_noun = noun
        self.hal.verb.set_value(self._current_verb, leading_zeros=True)
        self.hal.noun.set_value(self._current_noun, leading_zeros=True)

        self._monitor_noun = noun
        self._last_monitor_ms = time.ticks_ms()
        return self._refresh_monitored_noun()

    def _stop_monitor(self):
        self._monitor_noun = None

    def _refresh_monitored_noun(self):
        if self._active_prog is None or self._monitor_noun is None:
            return False
        data = self._active_prog.read_noun(self._monitor_noun)
        if data is None:
            self.trigger_prog_alarm()
            return False
        self._pulse_comp_acty()
        self.show_registers(*data)
        return True

    def request_input(self, verb, noun):
        """Umozni programu vyvolat blikajici zadavani dat (V21-V25) pro dany Noun."""
        verb = int(verb)
        noun = int(noun)
        if verb not in sys_cfg.LOAD_VERBS_REGISTERS:
            self._trigger_opr_err()
            return False
        if self._active_prog is None:
            return False
        allowed_verbs = self._active_prog.WRITABLE_NOUNS.get(noun, ())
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
        self.set_alarm(sys_cfg.ALARM_OPR_ERR, True, blink_period_ms=sys_cfg.ERR_FLASH_PERIOD_MS)

    def _handle_reset(self):
        """Obsluha RSET: zhasne OPR ERR / PROG a vrati parser do IDLE."""
        for alarm_name in sys_cfg.RESETTABLE_ALARMS:
            self.set_alarm(alarm_name, False)

        self.hal.verb.stop_blink()
        self.hal.noun.stop_blink()

        # Obnoveni zobrazeni aktualnich hodnot V/N, pokud byly rozpsane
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
        self.hal.verb.clear(keep_indicator=True)

    def _enter_noun_mode(self):
        self._state = sys_cfg.STATE_ENTER_NOUN
        self._entry_digits = ""
        self.hal.verb.stop_blink()
        self.hal.noun.stop_blink()
        self.hal.noun.clear(keep_indicator=True)

    def _handle_key(self, key):
        # RSET funguje vzdy (krome Lamp Testu reseneho v update)
        if key == sys_cfg.KEY_RSET:
            self._handle_reset()
            return

        # Ve stavu ERROR je povolen pouze RSET
        if self._state == sys_cfg.STATE_ERROR:
            return

        # KEY REL vraci displej programu, pokud blika kontrolka KEY REL
        if key == sys_cfg.KEY_KEY_REL and (self._key_rel_active or self._is_operator_typing()):
            self._handle_key_release()
            return

        # VERB a NOUN prepnou do zadavani prikazu (mimo prave probihajici ENTER_DATA)
        if key == sys_cfg.KEY_VERB:
            self._enter_verb_mode()
            return

        if key == sys_cfg.KEY_NOUN:
            if self._state == sys_cfg.STATE_ENTER_VERB and len(self._entry_digits) == sys_cfg.VN_ENTRY_DIGITS:
                self._current_verb = int(self._entry_digits)
                self.hal.verb.set_value(self._current_verb, leading_zeros=True)
            self._enter_noun_mode()
            return

        # Smerovani podle aktualniho stavu automatu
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

        # Cislo nebo +/- mimo zadavaci rezim -> autenticka chyba OPR ERR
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

        # V35: Lamp Test
        if verb == sys_cfg.VERB_LAMP_TEST:
            self._start_lamp_test()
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
            return

        # V06: Display Decimal (staticky snimek)
        if verb == sys_cfg.VERB_DISPLAY_DEC:
            if noun is None:
                self._trigger_opr_err()
                return
            self.show_noun(noun)
            return

        # V16: Monitor Decimal (kontinualni obnovovani)
        if verb == sys_cfg.VERB_MONITOR_DEC:
            if noun is None:
                self._trigger_opr_err()
                return
            self.start_monitor(noun)
            return

        # V21 - V25: Zadani dat do registru
        if verb in sys_cfg.LOAD_VERBS_REGISTERS:
            if noun is None or self._active_prog is None:
                self._trigger_opr_err()
                return
            allowed_verbs = self._active_prog.WRITABLE_NOUNS.get(noun, ())
            if verb not in allowed_verbs:
                self._trigger_opr_err()
                return
            self._stop_monitor()
            self._begin_data_entry(sys_cfg.LOAD_VERBS_REGISTERS[verb])
            return

        # Vlastni Verb obsluhovany aktivnim programem
        if self._active_prog is not None:
            self._pulse_comp_acty()
            if self._active_prog.on_verb(verb, noun):
                self._flush_pending_if_unlocked()
                return

        self._trigger_opr_err()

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
        reg_idx = self._data_target_regs[self._data_step_idx]
        self._get_data_reg_obj(reg_idx).clear(keep_indicator=True)

    def _handle_data_entry_key(self, key):
        reg_idx = self._data_target_regs[self._data_step_idx]
        reg_obj = self._get_data_reg_obj(reg_idx)

        # Znamenko + nebo - na zacatku prepina do desitkoveho rezimu (DEC)
        if key in (sys_cfg.KEY_PLUS, sys_cfg.KEY_MINUS):
            if self._data_reg_mode is not None or len(self._entry_digits) > 0:
                self._trigger_opr_err()
                return
            self._data_reg_mode = sys_cfg.MODE_DEC
            self._data_reg_sign = key
            reg_obj.set_raw_entry(self._data_reg_sign, self._entry_digits)
            return

        # Cislice: bez predchoziho +/- se vstup bere jako oktalovy (0-7)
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

        # CLR vymaze jen aktualne editovany registr
        if key == sys_cfg.KEY_CLR:
            self._prepare_current_data_reg()
            return

        # ENTR potvrdi hodnotu aktualniho registru
        if key == sys_cfg.KEY_ENTR:
            if len(self._entry_digits) == 0:
                self._trigger_opr_err()
                return

            if self._data_reg_mode == sys_cfg.MODE_OCT:
                parsed_val = int(self._entry_digits, sys_cfg.RADIX_OCTAL)
                reg_obj.set_octal(parsed_val, leading_zeros=True)
            else:
                signed_str = self._data_reg_sign + self._entry_digits
                parsed_val = int(signed_str, sys_cfg.RADIX_DECIMAL)
                reg_obj.set_value(parsed_val, leading_zeros=True, show_plus=True)

            self._data_collected_vals[reg_idx] = parsed_val
            self._data_collected_modes[reg_idx] = self._data_reg_mode

            # Pokud zbyvaji dalsi registry (V24 / V25), prejdeme na dalsi
            if self._data_step_idx + 1 < len(self._data_target_regs):
                self._data_step_idx += 1
                self._prepare_current_data_reg()
                return

            # Vsechny registry zadany -> ukoncit blikani a predat programu
            self.hal.verb.stop_blink()
            self.hal.noun.stop_blink()
            self._state = sys_cfg.STATE_IDLE
            self._pulse_comp_acty()

            ok = self._active_prog.write_noun(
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
            "r1": (self.hal.r1._sign, self.hal.r1.get_value()),
            "r2": (self.hal.r2._sign, self.hal.r2.get_value()),
            "r3": (self.hal.r3._sign, self.hal.r3.get_value()),
            "alarms": {name: seg.get_state() for name, seg in self.hal.alarms.items()},
            "key_leds": {name: seg.get_state() for name, seg in self.hal.key_leds.items()},
            "onboard_led": self.hal.led.get_state(),
        }

    def _restore_snapshot(self, snap):
        self.hal.clear_all()
        self.hal.prog.set_value(snap["prog"], leading_zeros=True)
        self.hal.verb.set_value(snap["verb"], leading_zeros=True)
        self.hal.noun.set_value(snap["noun"], leading_zeros=True)

        for reg, key in ((self.hal.r1, "r1"), (self.hal.r2, "r2"), (self.hal.r3, "r3")):
            sign, val = snap[key]
            if val is None:
                reg.clear(keep_indicator=True)
            elif sign is None:
                reg.set_octal(val, leading_zeros=True)
            else:
                reg.set_value(val, leading_zeros=True, show_plus=True)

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