"""
dsky_elements.py — Vrstvy abstrakce pro vystupy Apollo DSKY:
Segment -> Digit -> BaseRegister -> ControlRegister / DataRegister
"""

import time
import hw_config as cfg


class Segment:
    """Nejnizsi logicka jednotka sdruzujici 1 az N bitu posuvneho registru."""

    def __init__(self, name, bits, write_cb):
        self.name = name
        self.bits = tuple(bits)
        self._write_cb = write_cb

        self._logical_state = False
        self._physical_state = False

        self._is_blinking = False
        self._blink_period_ms = cfg.DEFAULT_BLINK_PERIOD_MS
        self._last_toggle_ms = cfg.TIME_ZERO_MS

        self._expire_at_ms = None
        self._expire_state = False

        self._apply_physical(False)

    def _apply_physical(self, state):
        state = bool(state)
        self._physical_state = state
        self._write_cb(self.bits, state)

    def set(self, state, duration_ms=None):
        """Nastavi stav segmentu. Volitelne po duration_ms prepne do opacneho stavu."""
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
        """Zapne segment (volitelne s automatickym vypnutim po duration_ms)."""
        self.set(True, duration_ms=duration_ms)

    def off(self):
        """Vypne segment a zrusi pripadne blikani i casovac."""
        self.set(False)

    def toggle(self):
        """Invertuje aktualni logicky stav segmentu."""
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
        """Zastavi blikani a nastavi segment do final_state."""
        self.set(final_state)

    def get_state(self):
        """Vraci aktualni fyzicky stav segmentu."""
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
