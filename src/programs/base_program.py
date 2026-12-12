"""
programs/base_program.py — Rodicovska trida pro vsechny uzivatelske programy DSKY.
Novy program staci umistit do slozky programs/, zdedit BaseProgram
a prepsat jen ty metody, ktere program potrebuje.
"""

import hw_config as hw_cfg
import sys_config as sys_cfg


class BaseProgram:
    """Zakladni rozhrani uzivatelskeho programu DSKY."""

    PROG_ID = -1
    NAME = "BASE"

    # Mnozina cisel NOUN, ktere lze cist pres V01-V07 a V11-V17
    READABLE_NOUNS = ()

    # Slovnik {noun: tuple_povolene_load_verby}, napr. {20: (21, 22, 24)}
    WRITABLE_NOUNS = {}

    def __init__(self, system, hal):
        self.sys = system
        self.hal = hal

    # -------------------------------------------------------------------------
    # Zivotni cyklus programu (volano systemem)
    # -------------------------------------------------------------------------
    def on_start(self):
        """Vola se pri prepnuti na tento program (pres V37 nebo pri bootu)."""
        pass

    def on_stop(self):
        """Vola se pred ukoncenim programu a prepnutim na jiny PROG."""
        pass

    def update(self, now_ms):
        """Neblokujici smycka programu na pozadi (volana v kazdem pruchodu)."""
        pass

    # -------------------------------------------------------------------------
    # Prace s NOUNy a VERBy (prepisuje potomek dle potreby)
    # -------------------------------------------------------------------------
    def read_noun(self, noun):
        """Vrati 3prvkovou n-tici hodnot pro (R1, R2, R3).
        Polozka muze byt:

          - int: zobrazi se jako znamenkove dekadicke cislo (-99999..+99999)
          - ("OCT", int): zobrazi se jako neznaminkove oktalove cislo (00000..77777)
          - None: registr zustane zhasnuty
        """
        return None

    def write_noun(self, noun, values, modes=None):
        """Zpracuje hodnoty zadane operatorem pres V21-V25.
        values: slovnik {cislo_registru: int_hodnota}, napr. {1: 15, 2: 27}
        modes:  slovnik {cislo_registru: "DEC" | "OCT"}
        Vraci True pri uspechu, False pri chybe rozsahu/validace (vyvola OPR ERR).
        """
        return False

    def on_verb(self, verb, noun):
        """Obsluha vlastnich nestandardnich Verbu specifickych pro program.
        Vraci True, pokud program Verb zpracoval, jinak False (vyvola OPR ERR).
        """
        return False

    # -------------------------------------------------------------------------
    # Prime udalosti klavesnice a ridicich prikazu (PRO / RSET / V32 / V34)
    # -------------------------------------------------------------------------
    def on_key(self, key):
        """Prima obsluha stisknute klavesy ve stavu IDLE (mimo VERB/NOUN/RSET).
        Vraci True, pokud program klavesu spotreboval.
        Pokud vrati False, system pouzije standardni pravidla (PRO / OPR ERR).
        """
        return False

    def on_proceed(self):
        """Vola se pri stisku PRO nebo prikazu V33, pokud jej nezpracoval on_key()."""
        pass

    def on_reset(self):
        """Vola se pri stisku RSET (po zhasnuti OPR ERR a PROG)."""
        pass

    def on_recycle(self):
        """Vola se pri prikazu V32 (navrat na zacatek aktualniho kroku programu)."""
        self.on_start()

    def on_terminate(self):
        """Vola se pri prikazu V34 (ukonceni aktualni operace / monitoringu)."""
        pass

    # -------------------------------------------------------------------------
    # Pomocne metody pro formatovani dat na DSKY displej
    # -------------------------------------------------------------------------
    @staticmethod
    def to_fixed(value, scale=100):
        """Prevede float/int na 5mistny integer s pevnou radovou carkou a orezem."""
        if value is None:
            return None
        scaled = int(round(float(value) * scale))
        if scaled > hw_cfg.DATA_REG_MAX:
            return hw_cfg.DATA_REG_MAX
        if scaled < hw_cfg.DATA_REG_MIN:
            return hw_cfg.DATA_REG_MIN
        return scaled

    @staticmethod
    def to_dp(value, scale=100000):
        """Prevede float/int na 10mistne cislo s dvojitou presnosti (DP) pro V07/V17."""
        if value is None:
            return None
        max_dp = 9_999_999_999
        scaled = int(round(float(value) * scale))
        if scaled > max_dp:
            return max_dp
        if scaled < -max_dp:
            return -max_dp
        return scaled

    @staticmethod
    def as_octal(value):
        """Oznaci celociselnou hodnotu pro zobrazeni v oktalove soustave."""
        if value is None:
            return None
        return (sys_cfg.MODE_OCT, int(value) & hw_cfg.OCTAL_MAX)