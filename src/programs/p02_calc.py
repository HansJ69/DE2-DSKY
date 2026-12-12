"""
programs/p02_calc.py — P02: Programovatelna kalkulacka pro Apollo DSKY.
R1 = prvni vstup, R2 = druhy vstup, R3 = vysledek.
NOUN urcuje matematickou operaci:

  - N01-N05: Cele ciselne operace ``(+, -, *, //, %)``
  - N11-N14: Desetinne operace s pevnou carkou x100 ``(+, -, *, /)``
  - N21-N25: Unarni operace nad R1 ``(sqrt, sqrt x100, x^2, -x, |x|)``

Custom Verby:

  - V40 Nxx: Prepocte aktualni hodnoty v R1 a R2 podle nove operace Nxx
  - V41:     Prohodi hodnoty registru R1 <-> R2 a prepocte vysledek
  - V42:     Vynuluje kalkulacku (R1=0, R2=0, R3=0) a spusti nove zadavani

Klavesa PRO (nebo V33):
  - Prenese vysledek z R3 do R1 (funkce Ans) a pripravi zadani dalsiho cisla.
"""

import math
import hw_config as hw_cfg
import sys_config as sys_cfg
from programs.base_program import BaseProgram


class CalcProgram(BaseProgram):
    """P02 — DSKY Kalkulacka (R1 op R2 -> R3)."""

    PROG_ID = 2
    NAME = "CALC"

    # Skupiny operaci podle cisla NOUN
    BINARY_INT_NOUNS = (1, 2, 3, 4, 5)
    BINARY_FIXED_NOUNS = (11, 12, 13, 14)
    UNARY_NOUNS = (21, 22, 23, 24, 25)

    READABLE_NOUNS = BINARY_INT_NOUNS + BINARY_FIXED_NOUNS + UNARY_NOUNS

    # Naplneni pres prazdny slovnik zabrani Pylance v uzamceni delky tuple[int, int, int]
    WRITABLE_NOUNS = {}
    for _n in BINARY_INT_NOUNS + BINARY_FIXED_NOUNS:
        WRITABLE_NOUNS[_n] = (
            sys_cfg.VERB_LOAD_R1,
            sys_cfg.VERB_LOAD_R2,
            sys_cfg.VERB_LOAD_R1_R2,
        )
    for _n in UNARY_NOUNS:
        WRITABLE_NOUNS[_n] = (sys_cfg.VERB_LOAD_R1,)
    del _n

    VERB_RECALC = 40    # V40 Nxx: Prepocet aktualnich vstupu jinou operaci
    VERB_SWAP = 41      # V41: Prohozeni R1 <-> R2 a prepocet
    VERB_CLEAR = 42     # V42: Vynulovani kalkulacky a novy vstup

    def __init__(self, system, hal):
        super().__init__(system, hal)
        self.r1_val = 0
        self.r2_val = 0
        self.r3_val = None
        self.active_noun = 1
        self.has_error = False

    # -------------------------------------------------------------------------
    # Zivotni cyklus programu
    # -------------------------------------------------------------------------
    def on_start(self):
        self.r1_val = 0
        self.r2_val = 0
        self.r3_val = 0
        self.active_noun = 1
        self.has_error = False
        # Po spusteni P02 rovnou vyzve k zadani R1 a R2 pro scitani (V24 N01)
        self.sys.request_input(sys_cfg.VERB_LOAD_R1_R2, self.active_noun)

    def on_stop(self):
        self.sys.set_alarm(sys_cfg.ALARM_OPR_ERR, False)

    def on_terminate(self):
        # V34: Vynuluje stav kalkulacky
        self.r1_val = 0
        self.r2_val = 0
        self.r3_val = None
        self.has_error = False

    def on_reset(self):
        # RSET: Zhasne chybovy priznak
        self.has_error = False

    # -------------------------------------------------------------------------
    # Vypocetni jadro kalkulacky
    # -------------------------------------------------------------------------
    @staticmethod
    def _in_range(val):
        return hw_cfg.DATA_REG_MIN <= val <= hw_cfg.DATA_REG_MAX

    def _compute(self, noun):
        """Vypocte vysledek pro dany NOUN. Vraci int nebo None pri chybe (deleni 0, preteceni)."""
        a = self.r1_val
        b = self.r2_val
        res = None

        # --- 1. Cele ciselne operace (N01-N05) ---
        if noun == 1:       # Scitani: R1 + R2
            res = a + b
        elif noun == 2:     # Odcitani: R1 - R2
            res = a - b
        elif noun == 3:     # Nasobeni: R1 * R2
            res = a * b
        elif noun == 4:     # Celociselne deleni: R1 / R2 (s orezem k nule)
            if b == 0:
                return None
            res = int(a / b)
        elif noun == 5:     # Zbytek po deleni: R1 % R2
            if b == 0:
                return None
            res = a % b

        # --- 2. Desetinne operace s pevnou carkou x100 (N11-N14) ---
        elif noun == 11:    # Desetinne scitani
            res = a + b
        elif noun == 12:    # Desetinne odcitani
            res = a - b
        elif noun == 13:    # Desetinne nasobeni: (R1 * R2) / 100
            raw = (a * b) / 100.0
            if not self._in_range(round(raw)):
                return None
            res = self.to_fixed(raw, scale=1)
        elif noun == 14:    # Desetinne deleni: (R1 * 100) / R2
            if b == 0:
                return None
            raw = (a * 100.0) / b
            if not self._in_range(round(raw)):
                return None
            res = self.to_fixed(raw, scale=1)

        # --- 3. Unarni operace nad R1 (N21-N25) ---
        elif noun == 21:    # Celociselna druha odmocnina: sqrt(R1)
            if a < 0:
                return None
            res = self.to_fixed(math.sqrt(a), scale=1)
        elif noun == 22:    # Desetinna druha odmocnina x100: sqrt(R1 / 100) * 100
            if a < 0:
                return None
            res = self.to_fixed(math.sqrt(a / 100.0), scale=100)
        elif noun == 23:    # Druha mocnina: R1^2
            res = a * a
        elif noun == 24:    # Zmena znamenka: -R1
            res = -a
        elif noun == 25:    # Absolutni hodnota: |R1|
            res = abs(a)
        else:
            return None

        if res is None or not self._in_range(res):
            return None
        return int(res)

    def _build_display_tuple(self, noun):
        """Sestavi trojici (R1, R2, R3) podle toho, zda jde o unarni nebo binarni operaci."""
        r2_out = None if noun in self.UNARY_NOUNS else self.r2_val
        return (self.r1_val, r2_out, self.r3_val)

    def _recalculate_and_show(self, noun):
        """Provede vypocet pro dany NOUN a vykresli R1-R3. Vraci True pri uspechu."""
        self.active_noun = noun
        result = self._compute(noun)
        if result is None:
            self.has_error = True
            self.r3_val = None
            self.sys.show_registers(*self._build_display_tuple(noun))
            return False

        self.has_error = False
        self.r3_val = result
        self.sys.show_registers(*self._build_display_tuple(noun))
        return True

    # -------------------------------------------------------------------------
    # Standardni rozhrani NOUN / VERB / PRO
    # -------------------------------------------------------------------------
    def read_noun(self, noun):
        """Umoznuje cist a prepocitavat operace pres V01-V07 a V11-V17."""
        if noun not in self.READABLE_NOUNS:
            return None
        self.active_noun = noun
        result = self._compute(noun)
        if result is None:
            self.has_error = True
            self.r3_val = None
            return None
        self.has_error = False
        self.r3_val = result
        return self._build_display_tuple(noun)

    def write_noun(self, noun, values, modes=None):
        """Prijme zadane vstupy z V21, V22 nebo V24 a okamzite vypocte R3."""
        if noun not in self.WRITABLE_NOUNS:
            return False

        if 1 in values:
            self.r1_val = values[1]
        if 2 in values:
            self.r2_val = values[2]

        return self._recalculate_and_show(noun)

    def on_verb(self, verb, noun):
        """Obsluha vlastnich prikazu V40 (Prepocet), V41 (Swap R1/R2) a V42 (Clear)."""
        # V40 Nxx: Prepocita aktualni R1 a R2 podle operace Nxx
        if verb == self.VERB_RECALC:
            target_noun = noun if noun is not None else self.active_noun
            if target_noun not in self.READABLE_NOUNS:
                return False
            self.hal.noun.set_value(target_noun, leading_zeros=True)
            return self._recalculate_and_show(target_noun)

        # V41: Prohodi R1 a R2 a prepocita aktualni operaci
        if verb == self.VERB_SWAP:
            self.r1_val, self.r2_val = self.r2_val, self.r1_val
            self.hal.noun.set_value(self.active_noun, leading_zeros=True)
            return self._recalculate_and_show(self.active_noun)

        # V42: Vynuluje registry a pripravi nove zadavani
        if verb == self.VERB_CLEAR:
            self.r1_val = 0
            self.r2_val = 0
            self.r3_val = 0
            self.has_error = False
            if self.active_noun in self.UNARY_NOUNS:
                self.sys.request_input(sys_cfg.VERB_LOAD_R1, self.active_noun)
            else:
                self.sys.request_input(sys_cfg.VERB_LOAD_R1_R2, self.active_noun)
            return True

        return False

    def on_proceed(self):
        """Klavesa PRO (nebo V33): prenese vysledek z R3 do R1 (Ans) pro navazujici vypocet."""
        if self.has_error or self.r3_val is None:
            self.sys.set_alarm(
                sys_cfg.ALARM_OPR_ERR,
                True,
                blink_period_ms=sys_cfg.ERR_FLASH_PERIOD_MS,
            )
            return

        self.r1_val = self.r3_val

        # U unarni operace (napr. sqrt nebo x^2) rovnou prepocita novy vysledek
        if self.active_noun in self.UNARY_NOUNS:
            if not self._recalculate_and_show(self.active_noun):
                self.sys.set_alarm(
                    sys_cfg.ALARM_OPR_ERR,
                    True,
                    blink_period_ms=sys_cfg.ERR_FLASH_PERIOD_MS,
                )
            return

        # U binarni operace zobrazi Ans v R1 a rozblika R2 pro zadani druheho cisla
        self.r2_val = 0
        self.r3_val = None
        self.sys.show_registers(self.r1_val, None, None)
        self.sys.request_input(sys_cfg.VERB_LOAD_R2, self.active_noun)