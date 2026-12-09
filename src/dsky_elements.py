"""
dsky_elements.py — Vrstvy abstrakce pro vystupy Apollo DSKY:
Segment -> Digit -> BaseRegister -> ControlRegister / DataRegister
"""

import time
import hw_config as cfg
from machine import Pin
import struct


class TimedOutput:
    """Zakladni trida pro binarni vystup s casovacem a neblokujicim blikanim."""

    def __init__(self, name):
        self.name = name
        self._logical_state = False
        self._physical_state = False

        self._is_blinking = False
        self._blink_period_ms = cfg.DEFAULT_BLINK_PERIOD_MS
        self._last_toggle_ms = cfg.TIME_ZERO_MS

        self._expire_at_ms = None
        self._expire_state = False

    def _apply_physical(self, state):
        raise NotImplementedError

    def set(self, state, duration_ms=None):
        """Nastavi stav vystupu. Volitelne po duration_ms prepne do opacneho stavu."""
        state = bool(state)
        self._is_blinking = False
        self._logical_state = state

        if duration_ms is not None and duration_ms > cfg.TIME_ZERO_MS:
            self._expire_at_ms = time.ticks_add(time.ticks_ms(), int(duration_ms))
            self._expire_state = not state
        else:
            self._expire_at_ms = None

        self._apply_physical(state)

    def on(self, duration_ms=None):
        """Zapne vystup (volitelne s automatickym vypnutim po duration_ms)."""
        self.set(True, duration_ms=duration_ms)

    def off(self):
        """Vypne vystup a zrusi pripadne blikani i casovac."""
        self.set(False)

    def toggle(self):
        """Invertuje aktualni logicky stav vystupu."""
        self.set(not self._logical_state)

    def blink(self, period_ms=cfg.DEFAULT_BLINK_PERIOD_MS, duration_ms=None):
        """Spusti neblokujici blikani. Volitelne po duration_ms blikani ukonci a zhasne."""
        now_ms = time.ticks_ms()
        self._is_blinking = True
        self._blink_period_ms = max(cfg.BLINK_HALF_DIVISOR, int(period_ms))
        self._last_toggle_ms = now_ms
        self._logical_state = True

        if duration_ms is not None and duration_ms > cfg.TIME_ZERO_MS:
            self._expire_at_ms = time.ticks_add(now_ms, int(duration_ms))
            self._expire_state = False
        else:
            self._expire_at_ms = None

        self._apply_physical(True)

    def stop_blink(self, final_state=False):
        """Zastavi blikani a nastavi vystup do final_state."""
        self.set(final_state)

    def get_state(self):
        """Vraci aktualni fyzicky stav vystupu."""
        return self._physical_state

    def update(self, now_ms):
        """Aktualizuje casovac a blikani. Vraci True, pokud se zmenil fyzicky stav."""
        changed = False

        if self._expire_at_ms is not None:
            if time.ticks_diff(now_ms, self._expire_at_ms) >= cfg.TIME_ZERO_MS:
                target_state = self._expire_state
                self._expire_at_ms = None
                self._is_blinking = False
                self._logical_state = target_state
                if self._physical_state != target_state:
                    self._apply_physical(target_state)
                    changed = True
                return changed

        if self._is_blinking:
            half_period = self._blink_period_ms // cfg.BLINK_HALF_DIVISOR
            if time.ticks_diff(now_ms, self._last_toggle_ms) >= half_period:
                self._last_toggle_ms = now_ms
                self._apply_physical(not self._physical_state)
                changed = True

        return changed


class Segment(TimedOutput):
    """Nejnizsi logicka jednotka sdruzujici 1 az N bitu posuvneho registru."""

    def __init__(self, name, bits, write_cb):
        super().__init__(name)
        self.bits = tuple(bits)
        self._write_cb = write_cb
        self._apply_physical(False)

    def _apply_physical(self, state):
        state = bool(state)
        self._physical_state = state
        self._write_cb(self.bits, state)


class OnboardLED(TimedOutput):
    """Vestavena LED na Raspberry Pi Pico 2 W (pres CYW43)."""

    def __init__(self, name="ONBOARD_LED"):
        super().__init__(name)
        self._pin = Pin("LED", Pin.OUT)
        self._apply_physical(False)

    def _apply_physical(self, state):
        state = bool(state)
        self._physical_state = state
        self._pin.value(1 if state else 0)


class Digit:
    """Sdruzuje 7 segmentu (A-G) do jedne 7segmentove cislice bez desetine tecky."""

    def __init__(self, name, segments):
        self.name = name
        self.segments = segments
        self._current_char = None
        self._current_mask = cfg.SEVEN_SEG_OFF_MASK

        self._is_blinking = False
        self._blink_period_ms = cfg.DEFAULT_BLINK_PERIOD_MS
        self._blink_visible = True
        self._last_toggle_ms = cfg.TIME_ZERO_MS

        self.clear()

    def _apply_mask(self, mask):
        for idx, seg_name in enumerate(cfg.SEG_ORDER):
            bit_on = bool((mask >> idx) & cfg.BIT_MASK_ONE)
            self.segments[seg_name].set(bit_on)

    def set_char(self, char):
        """Zobrazi cislici (0-9), pomlcku nebo zhasne (None / mezera)."""
        if char is None:
            char_str = cfg.CHAR_BLANK
        else:
            char_str = str(char)

        if char_str not in cfg.SEVEN_SEG_FONT:
            raise ValueError("Nepodporovany znak pro Digit '{}': {!r}".format(self.name, char))

        self._current_char = None if char_str == cfg.CHAR_BLANK else char_str
        self._current_mask = cfg.SEVEN_SEG_FONT[char_str]

        if not self._is_blinking or self._blink_visible:
            self._apply_mask(self._current_mask)

    def set_raw_mask(self, mask):
        """Nastavi segmenty primo 7bitovou maskou (bit 0 = A .. bit 6 = G)."""
        self._current_char = None
        self._current_mask = int(mask) & cfg.SEVEN_SEG_ALL_ON_MASK
        if not self._is_blinking or self._blink_visible:
            self._apply_mask(self._current_mask)

    def get_segment(self, seg_name):
        """Vrati referenci na konkretni Segment ('A'-'G') pro prime ovladani."""
        key = seg_name.upper()
        if key not in self.segments:
            raise KeyError("Neznamy segment {!r} v digitu '{}'".format(seg_name, self.name))
        return self.segments[key]

    def get_physical_mask(self):
        """Vrati aktualni fyzickou 7bitovou masku segmentu (bit 0 = A .. bit 6 = G)."""
        mask = 0
        for idx, seg_name in enumerate(cfg.SEG_ORDER):
            if self.segments[seg_name].get_state():
                mask |= (1 << idx)
        return mask

    def set_visible(self, visible):
        """Interni pomocna metoda pro synchronni skryti/zobrazeni pri blikani registru."""
        if visible:
            self._apply_mask(self._current_mask)
        else:
            self._apply_mask(cfg.SEVEN_SEG_OFF_MASK)

    def clear(self):
        """Zhasne cislici a zrusi blikani."""
        self._is_blinking = False
        self._blink_visible = True
        self._current_char = None
        self._current_mask = cfg.SEVEN_SEG_OFF_MASK
        self._apply_mask(cfg.SEVEN_SEG_OFF_MASK)

    def blink(self, period_ms=cfg.DEFAULT_BLINK_PERIOD_MS):
        """Spusti synchronni blikani aktualne zobrazeneho znaku."""
        self._is_blinking = True
        self._blink_period_ms = max(cfg.BLINK_HALF_DIVISOR, int(period_ms))
        self._blink_visible = True
        self._last_toggle_ms = time.ticks_ms()
        self._apply_mask(self._current_mask)

    def stop_blink(self):
        """Ukonci blikani a ponecha zobrazeny aktualni znak."""
        self._is_blinking = False
        self._blink_visible = True
        self._apply_mask(self._current_mask)

    def test(self):
        """Rozsviti vsechny segmenty cislice ('8')."""
        self._is_blinking = False
        self._blink_visible = True
        self.set_char(cfg.CHAR_TEST)

    def update(self, now_ms):
        """Aktualizuje blikani digitu i vsech jeho jednotlivych segmentu."""
        changed = False

        if self._is_blinking:
            half_period = self._blink_period_ms // cfg.BLINK_HALF_DIVISOR
            if time.ticks_diff(now_ms, self._last_toggle_ms) >= half_period:
                self._last_toggle_ms = now_ms
                self._blink_visible = not self._blink_visible
                self.set_visible(self._blink_visible)
                changed = True

        for seg in self.segments.values():
            if seg.update(now_ms):
                changed = True

        return changed


class BaseRegister:
    """Spolecny zaklad pro 2mistne i 5mistne registry DSKY."""

    def __init__(self, name, digits, indicator):
        self.name = name
        self.digits = list(digits)
        self.indicator = indicator

        self._is_blinking = False
        self._blink_period_ms = cfg.DEFAULT_BLINK_PERIOD_MS
        self._blink_visible = True
        self._blink_include_indicator = False
        self._last_toggle_ms = cfg.TIME_ZERO_MS

    def get_digit(self, index):
        """Vrati instanci Digit na pozici index (0 = nejlevejsi / MSB)."""
        return self.digits[index]

    def get_panel_state(self):
        """Vrati slovnik s aktualnim fyzickym stavem indikatoru a vsech digitu."""
        return {
            "ind": self.indicator.get_state(),
            "digits": [d.get_physical_mask() for d in self.digits],
        }

    def set_indicator(self, state, duration_ms=None):
        """Nastavi stav vyberoveho/nadpisoveho segmentu registru."""
        self.indicator.set(state, duration_ms=duration_ms)

    def _apply_visibility(self, visible):
        for digit in self.digits:
            digit.set_visible(visible)
        if self._blink_include_indicator:
            self.indicator.set(visible)

    def clear(self, keep_indicator=True):
        """Zhasne vsechny cislice a zrusi blikani registru."""
        self._is_blinking = False
        self._blink_visible = True
        for digit in self.digits:
            digit.clear()
        if not keep_indicator:
            self.indicator.off()

    def blink(self, period_ms=cfg.DEFAULT_BLINK_PERIOD_MS, include_indicator=False):
        """Spusti synchronni blikani hodnot v registru."""
        self._is_blinking = True
        self._blink_period_ms = max(cfg.BLINK_HALF_DIVISOR, int(period_ms))
        self._blink_visible = True
        self._blink_include_indicator = bool(include_indicator)
        self._last_toggle_ms = time.ticks_ms()
        self._apply_visibility(True)

    def stop_blink(self):
        """Zastavi blikani registru a obnovi zobrazeni hodnot."""
        self._is_blinking = False
        self._blink_visible = True
        self._apply_visibility(True)

    def test(self):
        """Rozsviti vsechny cislice na '8' a zapne indikator."""
        self._is_blinking = False
        self._blink_visible = True
        for digit in self.digits:
            digit.test()
        self.indicator.on()

    def update(self, now_ms):
        """Aktualizuje synchronni blikani registru a vsech vnorenych prvku."""
        changed = False

        if self._is_blinking:
            half_period = self._blink_period_ms // cfg.BLINK_HALF_DIVISOR
            if time.ticks_diff(now_ms, self._last_toggle_ms) >= half_period:
                self._last_toggle_ms = now_ms
                self._blink_visible = not self._blink_visible
                self._apply_visibility(self._blink_visible)
                changed = True

        for digit in self.digits:
            if digit.update(now_ms):
                changed = True

        if self.indicator.update(now_ms):
            changed = True

        return changed


class ControlRegister(BaseRegister):
    """Registr Typ 1: 2 cislice bez znamenka (PROG, VERB, NOUN), rozsah 00-99."""

    def __init__(self, name, digits, indicator):
        super().__init__(name, digits, indicator)
        self._value = None

    def set_value(self, value, leading_zeros=True):
        """Nastavi cele cislo 0-99, nebo None pro zhasnuti."""
        if value is None:
            self._value = None
            for digit in self.digits:
                digit.clear()
            return

        val = int(value)
        if val < cfg.CONTROL_REG_MIN or val > cfg.CONTROL_REG_MAX:
            raise ValueError(
                "Hodnota {} je mimo rozsah registru '{}' ({}..{})".format(
                    val, self.name, cfg.CONTROL_REG_MIN, cfg.CONTROL_REG_MAX
                )
            )

        self._value = val
        text = str(val)
        pad_char = cfg.CHAR_ZERO if leading_zeros else cfg.CHAR_BLANK
        padded = (pad_char * (cfg.CONTROL_REG_DIGITS - len(text))) + text

        for idx, ch in enumerate(padded):
            self.digits[idx].set_char(ch)

    def set_text(self, text):
        """Nastavi 1-2 znaky zleva (vhodne pri postupnem psani z klavesnice)."""
        self._value = None
        padded = str(text)[:cfg.CONTROL_REG_DIGITS]
        padded = padded + (cfg.CHAR_BLANK * (cfg.CONTROL_REG_DIGITS - len(padded)))
        for idx, ch in enumerate(padded):
            self.digits[idx].set_char(ch)

    def get_value(self):
        """Vrati posledni nastavenou ciselnou hodnotu (nebo None)."""
        return self._value


class DataRegister(BaseRegister):
    """Registr Typ 2: 5 cislic + znamenko + LINE (R1, R2, R3), rozsah -99999..+99999."""

    def __init__(self, name, digits, indicator, sign_plus, sign_minus):
        super().__init__(name, digits, indicator)
        self.sign_plus = sign_plus
        self.sign_minus = sign_minus
        self._sign = None
        self._value = None

    def _apply_sign(self, sign):
        """Pro '+' sviti oba segmenty (plus i minus), pro '-' jen minus, pro None nic."""
        if sign == cfg.SIGN_PLUS:
            self.sign_plus.on()
            self.sign_minus.on()
        elif sign == cfg.SIGN_MINUS:
            self.sign_plus.off()
            self.sign_minus.on()
        elif sign is None:
            self.sign_plus.off()
            self.sign_minus.off()
        else:
            raise ValueError("Neplatne znamenko pro '{}': {!r}".format(self.name, sign))

    def _apply_visibility(self, visible):
        super()._apply_visibility(visible)
        if visible:
            self._apply_sign(self._sign)
        else:
            self.sign_plus.off()
            self.sign_minus.off()

    def get_panel_state(self):
        """Vrati stav registru vcetne fyzickeho stavu znamenek + a -."""
        state = super().get_panel_state()
        state["plus"] = self.sign_plus.get_state()
        state["minus"] = self.sign_minus.get_state()
        return state

    def set_sign(self, sign):
        """Nastavi znamenko ('+', '-', nebo None)."""
        self._sign = sign
        if not self._is_blinking or self._blink_visible:
            self._apply_sign(sign)
    
    def set_value(self, value, leading_zeros=True, show_plus=True):
        """Nastavi cele cislo -99999..+99999, nebo None pro zhasnuti."""
        if value is None:
            self._value = None
            self.set_sign(None)
            for digit in self.digits:
                digit.clear()
            return

        val = int(value)
        if val < cfg.DATA_REG_MIN or val > cfg.DATA_REG_MAX:
            raise ValueError(
                "Hodnota {} je mimo rozsah registru '{}' ({}..{})".format(
                    val, self.name, cfg.DATA_REG_MIN, cfg.DATA_REG_MAX
                )
            )

        self._value = val
        if val < cfg.ZERO_VALUE:
            self.set_sign(cfg.SIGN_MINUS)
        else:
            self.set_sign(cfg.SIGN_PLUS if show_plus else None)

        abs_text = str(abs(val))
        pad_char = cfg.CHAR_ZERO if leading_zeros else cfg.CHAR_BLANK
        padded = (pad_char * (cfg.DATA_REG_DIGITS - len(abs_text))) + abs_text

        for idx, ch in enumerate(padded):
            self.digits[idx].set_char(ch)

    def set_octal(self, value, leading_zeros=True):
        """Zobrazi neznaminkovou oktalovou hodnotu (0..32767 -> 00000..77777)."""
        if value is None:
            self.set_value(None)
            return

        val = int(value)
        if val < cfg.OCTAL_MIN or val > cfg.OCTAL_MAX:
            raise ValueError(
                "Oktalova hodnota {} je mimo rozsah ({}..{})".format(
                    val, cfg.OCTAL_MIN, cfg.OCTAL_MAX
                )
            )

        self._value = val
        self.set_sign(None)

        oct_text = oct(val)[2:]
        pad_char = cfg.CHAR_ZERO if leading_zeros else cfg.CHAR_BLANK
        padded = (pad_char * (cfg.DATA_REG_DIGITS - len(oct_text))) + oct_text

        for idx, ch in enumerate(padded):
            self.digits[idx].set_char(ch)

    def set_raw_entry(self, sign, digits_str):
        """Nastavi znamenko a postupne zadavane cislice zleva (pro interaktivni vstup)."""
        self._value = None
        self.set_sign(sign)
        padded = str(digits_str)[:cfg.DATA_REG_DIGITS]
        padded = padded + (cfg.CHAR_BLANK * (cfg.DATA_REG_DIGITS - len(padded)))
        for idx, ch in enumerate(padded):
            self.digits[idx].set_char(ch)

    def clear(self, keep_indicator=True):
        """Zhasne cislice i znamenko."""
        self._value = None
        self._sign = None
        self.sign_plus.off()
        self.sign_minus.off()
        super().clear(keep_indicator=keep_indicator)

    def test(self):
        """Rozsviti vsechny cislice na '8', znamenko '+' a indikator LINE."""
        super().test()
        self._sign = cfg.SIGN_PLUS
        self._apply_sign(cfg.SIGN_PLUS)

    def get_value(self):
        """Vrati posledni nastavenou ciselnou hodnotu (nebo None)."""
        return self._value

    def update(self, now_ms):
        changed = super().update(now_ms)
        if self.sign_plus.update(now_ms):
            changed = True
        if self.sign_minus.update(now_ms):
            changed = True
        return changed


class HTU21D:
    """Neblokujici ovladac pro teplomer a vlhkomer HTU21D (No-Hold Master)."""

    _CMD_TRIG_TEMP = b"\xF3"
    _CMD_TRIG_HUM = b"\xF5"
    _CMD_SOFT_RESET = b"\xFE"

    _STATE_IDLE = 0
    _STATE_WAIT_TEMP = 1
    _STATE_WAIT_HUM = 2

    def __init__(self, i2c, addr=cfg.HTU21D_ADDR, poll_period_ms=cfg.HTU21D_POLL_PERIOD_MS):
        self._i2c = i2c
        self._addr = addr
        self._poll_period_ms = poll_period_ms

        self._state = self._STATE_IDLE
        self._state_ts = time.ticks_ms()
        self._last_cycle_ms = time.ticks_add(self._state_ts, -poll_period_ms)

        self._raw_temp = None
        self._raw_hum = None
        self._temp_c = None
        self._hum_rh = None
        self._buf = bytearray(3)

        self._i2c.writeto(self._addr, self._CMD_SOFT_RESET)

    @staticmethod
    def _check_crc(msb, lsb, crc):
        rem = (msb << 8) | lsb
        rem <<= 8
        rem |= crc
        div = 0x988000
        for i in range(16):
            if rem & (1 << (23 - i)):
                rem ^= div
            div >>= 1
        return rem == 0

    def update(self, now_ms):
        """Ridi stavovy automat mereni. Vraci True po dokonceni mereni obou velicin."""
        if self._state == self._STATE_IDLE:
            if time.ticks_diff(now_ms, self._last_cycle_ms) >= self._poll_period_ms:
                self._i2c.writeto(self._addr, self._CMD_TRIG_TEMP)
                self._state = self._STATE_WAIT_TEMP
                self._state_ts = now_ms
            return False

        if self._state == self._STATE_WAIT_TEMP:
            if time.ticks_diff(now_ms, self._state_ts) >= cfg.HTU21D_MEAS_TIME_MS:
                self._i2c.readfrom_into(self._addr, self._buf)
                if self._check_crc(self._buf[0], self._buf[1], self._buf[2]):
                    raw = ((self._buf[0] << 8) | self._buf[1]) & 0xFFFC
                    self._raw_temp = raw
                    self._temp_c = -46.85 + 175.72 * (raw / 65536.0)
                self._i2c.writeto(self._addr, self._CMD_TRIG_HUM)
                self._state = self._STATE_WAIT_HUM
                self._state_ts = now_ms
            return False

        if self._state == self._STATE_WAIT_HUM:
            if time.ticks_diff(now_ms, self._state_ts) >= cfg.HTU21D_MEAS_TIME_MS:
                self._i2c.readfrom_into(self._addr, self._buf)
                if self._check_crc(self._buf[0], self._buf[1], self._buf[2]):
                    raw = ((self._buf[0] << 8) | self._buf[1]) & 0xFFFC
                    self._raw_hum = raw
                    hum = -6.0 + 125.0 * (raw / 65536.0)
                    self._hum_rh = max(0.0, min(100.0, hum))
                self._state = self._STATE_IDLE
                self._last_cycle_ms = now_ms
                return True
            return False

        return False

    def is_ready(self):
        return self._temp_c is not None and self._hum_rh is not None

    def get_temp(self):
        return self._temp_c

    def get_humidity(self):
        return self._hum_rh

    def get_raw(self):
        return {"temp_raw": self._raw_temp, "humidity_raw": self._raw_hum}

    def get_all(self):
        return {"temp_c": self._temp_c, "humidity_rh": self._hum_rh}


class MPU6050:
    """Ovladac pro 6osy gyroskop a akcelerometr MPU-6050."""

    _REG_PWR_MGMT_1 = 0x6B
    _REG_CONFIG = 0x1A
    _REG_GYRO_CFG = 0x1B
    _REG_ACCEL_CFG = 0x1C
    _REG_DATA_START = 0x3B

    # Vychozi rozsahy: +-2g (16384 LSB/g), +-250 deg/s (131 LSB/(deg/s))
    _ACCEL_SCALE = 16384.0
    _GYRO_SCALE = 131.0

    def __init__(self, i2c, addr=cfg.MPU6050_ADDR, poll_period_ms=cfg.MPU6050_POLL_PERIOD_MS):
        self._i2c = i2c
        self._addr = addr
        self._poll_period_ms = poll_period_ms
        self._last_poll_ms = time.ticks_add(time.ticks_ms(), -poll_period_ms)

        self._buf = bytearray(14)
        self._raw = (0, 0, 0, 0, 0, 0, 0)
        self._gyro_offset = [0.0, 0.0, 0.0]

        self._accel = (0.0, 0.0, 0.0)
        self._gyro = (0.0, 0.0, 0.0)
        self._temp_c = 0.0

        # Probuzeni ze sleep rezimu + DLPF ~44 Hz + zakladni rozsahy
        self._i2c.writeto_mem(self._addr, self._REG_PWR_MGMT_1, b"\x00")
        self._i2c.writeto_mem(self._addr, self._REG_CONFIG, b"\x03")
        self._i2c.writeto_mem(self._addr, self._REG_GYRO_CFG, b"\x00")
        self._i2c.writeto_mem(self._addr, self._REG_ACCEL_CFG, b"\x00")

    def _read_burst(self):
        self._i2c.readfrom_mem_into(self._addr, self._REG_DATA_START, self._buf)
        ax, ay, az, temp, gx, gy, gz = struct.unpack(">hhhhhhh", self._buf)
        self._raw = (ax, ay, az, temp, gx, gy, gz)

        self._accel = (
            ax / self._ACCEL_SCALE,
            ay / self._ACCEL_SCALE,
            az / self._ACCEL_SCALE,
        )
        self._temp_c = (temp / 340.0) + 36.53
        self._gyro = (
            (gx / self._GYRO_SCALE) - self._gyro_offset[0],
            (gy / self._GYRO_SCALE) - self._gyro_offset[1],
            (gz / self._GYRO_SCALE) - self._gyro_offset[2],
        )

    def calibrate_gyro(self, samples=100):
        """Vypocte klidovy offset gyroskopu (volat pri startu v klidu)."""
        sx = sy = sz = 0.0
        for _ in range(samples):
            self._i2c.readfrom_mem_into(self._addr, self._REG_DATA_START, self._buf)
            _, _, _, _, gx, gy, gz = struct.unpack(">hhhhhhh", self._buf)
            sx += gx / self._GYRO_SCALE
            sy += gy / self._GYRO_SCALE
            sz += gz / self._GYRO_SCALE
            time.sleep_ms(2)
        self._gyro_offset = [sx / samples, sy / samples, sz / samples]

    def update(self, now_ms):
        """Vycita data v nastavene periode. Vraci True pri nove vzorkovane hodnote."""
        if time.ticks_diff(now_ms, self._last_poll_ms) >= self._poll_period_ms:
            self._last_poll_ms = now_ms
            self._read_burst()
            return True
        return False

    def get_accel(self):
        return self._accel

    def get_gyro(self):
        return self._gyro

    def get_temp(self):
        return self._temp_c

    def get_raw(self):
        ax, ay, az, temp, gx, gy, gz = self._raw
        return {
            "accel_raw": (ax, ay, az),
            "gyro_raw": (gx, gy, gz),
            "temp_raw": temp,
        }

    def get_all(self):
        return {
            "accel_g": self._accel,
            "gyro_dps": self._gyro,
            "temp_c": self._temp_c,
        }


class QMC5883P:
    """Ovladac pro 3osy magnetometr QMC5883P (adresa 0x2C)."""

    _REG_DATA_START = 0x01
    _REG_STATUS = 0x09
    _REG_CTRL_1 = 0x0A
    _REG_CTRL_2 = 0x0B
    _REG_SIGN = 0x29

    # Rozsah +-8G -> 3750 LSB/Gauss (= 37.5 LSB/uT)
    _LSB_PER_UT = 37.5

    def __init__(self, i2c, addr=cfg.QMC5883P_ADDR, poll_period_ms=cfg.QMC5883P_POLL_PERIOD_MS):
        self._i2c = i2c
        self._addr = addr
        self._poll_period_ms = poll_period_ms
        self._last_poll_ms = time.ticks_add(time.ticks_ms(), -poll_period_ms)

        self._buf = bytearray(6)
        self._status_buf = bytearray(1)
        self._raw = (0, 0, 0)
        self._mag_ut = (0.0, 0.0, 0.0)

        # Inicializace QMC5883P: definice os, rozsah +-8G, kontinualni rezim 50 Hz
        self._i2c.writeto_mem(self._addr, self._REG_SIGN, b"\x06")
        self._i2c.writeto_mem(self._addr, self._REG_CTRL_2, b"\x08")
        self._i2c.writeto_mem(self._addr, self._REG_CTRL_1, b"\x05")

    def update(self, now_ms):
        """Zkontroluje DRDY a vycte magneticke pole v uT. Vraci True pri novych datech."""
        if time.ticks_diff(now_ms, self._last_poll_ms) < self._poll_period_ms:
            return False

        self._last_poll_ms = now_ms
        self._i2c.readfrom_mem_into(self._addr, self._REG_STATUS, self._status_buf)
        if not (self._status_buf[0] & 0x01):
            return False

        self._i2c.readfrom_mem_into(self._addr, self._REG_DATA_START, self._buf)
        mx, my, mz = struct.unpack("<hhh", self._buf)
        self._raw = (mx, my, mz)
        self._mag_ut = (
            mx / self._LSB_PER_UT,
            my / self._LSB_PER_UT,
            mz / self._LSB_PER_UT,
        )
        return True

    def get_mag(self):
        return self._mag_ut

    def get_raw(self):
        return self._raw

    def get_all(self):
        return {"mag_ut": self._mag_ut}

class GPS_NEO6M:
    """Neblokujici UART ovladac a NMEA parser (GGA/RMC) pro GPS NEO-6M."""

    def __init__(self, uart):
        self._uart = uart
        self._rx_buf = bytearray()
        self._last_raw = ""

        self._has_fix = False
        self._lat = None
        self._lon = None
        self._alt_m = None
        self._speed_kmh = None
        self._course_deg = None
        self._satellites = 0
        self._utc_time = None
        self._utc_date = None

    @staticmethod
    def _verify_checksum(sentence):
        if not sentence.startswith("$") or "*" not in sentence:
            return False
        body, chk = sentence[1:].split("*", 1)
        if len(chk) < 2:
            return False
        calc = 0
        for ch in body:
            calc ^= ord(ch)
        try:
            return calc == int(chk[:2], 16)
        except ValueError:
            return False

    @staticmethod
    def _nmea_to_deg(val_str, hemi):
        if not val_str or not hemi:
            return None
        dot = val_str.find(".")
        if dot < 3:
            return None
        deg = int(val_str[:dot - 2])
        mins = float(val_str[dot - 2:])
        res = deg + (mins / 60.0)
        if hemi in ("S", "W"):
            res = -res
        return res

    def _parse_sentence(self, line):
        if not self._verify_checksum(line):
            return False

        self._last_raw = line
        parts = line.split("*")[0].split(",")
        msg_type = parts[0][3:]  # napr. GGA nebo RMC (funguje pro GP i GN)

        if msg_type == "GGA" and len(parts) >= 10:
            self._utc_time = parts[1] or self._utc_time
            fix_q = int(parts[6]) if parts[6].isdigit() else 0
            self._has_fix = fix_q > 0
            self._satellites = int(parts[7]) if parts[7].isdigit() else 0
            if self._has_fix:
                self._lat = self._nmea_to_deg(parts[2], parts[3])
                self._lon = self._nmea_to_deg(parts[4], parts[5])
                if parts[9]:
                    self._alt_m = float(parts[9])
            return True

        if msg_type == "RMC" and len(parts) >= 10:
            self._utc_time = parts[1] or self._utc_time
            self._utc_date = parts[9] or self._utc_date
            self._has_fix = (parts[2] == "A")
            if self._has_fix:
                self._lat = self._nmea_to_deg(parts[3], parts[4])
                self._lon = self._nmea_to_deg(parts[5], parts[6])
                if parts[7]:
                    self._speed_kmh = float(parts[7]) * 1.852
                if parts[8]:
                    self._course_deg = float(parts[8])
            return True

        return False

    def update(self, now_ms=None):
        """Precte dostupne znaky z UARTu. Vraci True, pokud byla naparsovana nova veta."""
        updated = False
        while self._uart.any():
            data = self._uart.read(self._uart.any())
            if not data:
                break
            for b in data:
                if b == 10:  # '\n'
                    try:
                        line = self._rx_buf.decode("ascii").strip()
                    except UnicodeError:
                        line = ""
                    self._rx_buf = bytearray()
                    if line and self._parse_sentence(line):
                        updated = True
                elif b != 13:  # ignoruj '\r'
                    if len(self._rx_buf) < 128:
                        self._rx_buf.append(b)
                    else:
                        self._rx_buf = bytearray()
        return updated

    def has_fix(self):
        return self._has_fix

    def get_position(self):
        return (self._lat, self._lon, self._alt_m)

    def get_speed(self):
        return self._speed_kmh

    def get_time(self):
        return (self._utc_date, self._utc_time)

    def get_raw_sentence(self):
        return self._last_raw

    def get_all(self):
        return {
            "has_fix": self._has_fix,
            "lat": self._lat,
            "lon": self._lon,
            "alt_m": self._alt_m,
            "speed_kmh": self._speed_kmh,
            "course_deg": self._course_deg,
            "satellites": self._satellites,
            "utc_time": self._utc_time,
            "utc_date": self._utc_date,
        }