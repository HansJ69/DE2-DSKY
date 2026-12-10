"""
programs/p99_demo.py — P99: Ukazka plneho prevzeti vsech LED a segmentu DSKY.
- Vlastni 7-segmentove znaky a animace napric PROG, VERB, NOUN i R1-R3
- Samostatne ovladani svisleho/vodorovneho segmentu znamenka a car LINE
- Svetelny had po vsech 14 alarmech a 19 klavesach
- Klavesy '+' a '-' meni rychlost animace, ostatni rozsviti prislusnou klavesu
"""

import time
import hw_config as hw_cfg
import sys_config as sys_cfg
from programs.base_program import BaseProgram


class FunProgram(BaseProgram):
    PROG_ID = 99
    NAME = "SHOW"

    # Vlastni 7-segmentove masky (bit 0=A, 1=B, 2=C, 3=D, 4=E, 5=F, 6=G)
    GLYPHS = {
        "A": 0b1110111,
        "P": 0b1110011,
        "O": 0b0111111,
        "L": 0b0111000,
        "H": 0b1110110,
        "E": 0b1111001,
        "r": 0b1010000,
        "o": 0b1011100,
        "U": 0b0111110,
        "S": 0b1101101,
        " ": 0b0000000,
    }

    # Bezici segment po obvodu cislice (A -> B -> C -> D -> E -> F)
    SPINNER_MASKS = (0b0000001, 0b0000010, 0b0000100, 0b0001000, 0b0010000, 0b0100000)

    ALARM_ORDER = (
        "UPLINK ACTY", "TEMP",
        "NO ATT", "GIMBAL LOCK",
        "STBY", "PROG",
        "KEY REL", "RESTART",
        "OPR ERR", "TRACKER",
        "PRIO DISP", "ALT",
        "NO DAP", "VEL",
    )

    KEY_LED_ORDER = (
        "VERB", "PLUS", "7", "8", "9", "CLR",
        "NOUN", "MINUS", "4", "5", "6", "PRO",
        "0", "1", "2", "3", "KEYREL", "ENTR", "RSET",
    )

    def __init__(self, system, hal):
        super().__init__(system, hal)
        self._step = 0
        self._last_tick_ms = 0
        self._step_period_ms = 140

    def _write_custom_word(self, reg, word):
        """Zapise libovolny 2- nebo 5-znakovy text z GLYPHS do registru."""
        for idx, digit in enumerate(reg.digits):
            ch = word[idx] if idx < len(word) else " "
            digit.set_raw_mask(self.GLYPHS.get(ch, 0))

    def on_start(self):
        self._step = 0
        self._last_tick_ms = time.ticks_ms()
        self.hal.clear_all()
        self.hal.comp_acty.blink(period_ms=400)

    def on_stop(self):
        # Uklid po sobe, aby nezustaly svitit alarmy nebo podsviceni klaves
        self.hal.clear_all()

    def on_key(self, key):
        # '+' zrychli animaci, '-' ji zpomali
        if key == sys_cfg.KEY_PLUS:
            self._step_period_ms = max(30, self._step_period_ms - 30)
            return True
        if key == sys_cfg.KEY_MINUS:
            self._step_period_ms = min(600, self._step_period_ms + 30)
            return True

        # Rozsviti na 400 ms LED prave stisknute klavesy
        led_name = {"+": "PLUS", "-": "MINUS", "KEY REL": "KEYREL"}.get(key, key)
        if led_name in self.hal.key_leds:
            self.hal.key_leds[led_name].on(duration_ms=400)
        return True

    def update(self, now_ms):
        if time.ticks_diff(now_ms, self._last_tick_ms) < self._step_period_ms:
            return
        self._last_tick_ms = now_ms
        self._step += 1

        # 1. Pokud operator zrovna nepise prikaz (napr. V37), ovladame i PROG/VERB/NOUN
        if not self.sys._is_operator_typing():
            self.hal.prog.indicator.set((self._step % 2) == 0)
            self.hal.verb.indicator.set((self._step % 2) == 1)
            self.hal.noun.indicator.set((self._step % 4) < 2)

            self._write_custom_word(self.hal.prog, "US")
            self._write_custom_word(self.hal.verb, "Hi")
            spin = self.SPINNER_MASKS[self._step % len(self.SPINNER_MASKS)]
            self.hal.noun.get_digit(0).set_raw_mask(spin)
            self.hal.noun.get_digit(1).set_raw_mask(spin)

        # 2. Vlastni texty a vlneni segmentu v R1, R2, R3
        self._write_custom_word(self.hal.r1, "APOLO")
        self._write_custom_word(self.hal.r2, "ErrOr" if (self._step % 10) < 3 else "HELLO")

        for i in range(hw_cfg.DATA_REG_DIGITS):
            m = self.SPINNER_MASKS[(self._step + i) % len(self.SPINNER_MASKS)]
            self.hal.r3.get_digit(i).set_raw_mask(m)

        # 3. Triky se znamenky (svisla carka '|' samostatne bez '-') a carami LINE
        self.hal.r1.sign_plus.set((self._step % 2) == 0)
        self.hal.r1.sign_minus.off()
        self.hal.r2.sign_minus.set((self._step % 2) == 1)
        self.hal.r2.sign_plus.off()
        self.hal.r3.set_sign("+" if (self._step % 4) < 2 else "-")

        self.hal.r1.indicator.set((self._step % 3) == 0)
        self.hal.r2.indicator.set((self._step % 3) == 1)
        self.hal.r3.indicator.set((self._step % 3) == 2)

        # 4. Svetelny had po alarmech a klavesach
        prev_alarm = self.ALARM_ORDER[(self._step - 1) % len(self.ALARM_ORDER)]
        curr_alarm = self.ALARM_ORDER[self._step % len(self.ALARM_ORDER)]
        self.hal.alarms[prev_alarm].off()
        self.hal.alarms[curr_alarm].on()

        curr_key = self.KEY_LED_ORDER[self._step % len(self.KEY_LED_ORDER)]
        self.hal.key_leds[curr_key].on(duration_ms=self._step_period_ms * 2)