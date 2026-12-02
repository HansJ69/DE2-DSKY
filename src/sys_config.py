"""
sys_config.py — Systemove konstanty pro Apollo DSKY firmware.
Obsahuje standardni kody Verbu, stavy automatu, periody blikani a limity vstupu.
"""

# =============================================================================
# 1. STAVY SYSTEMOVEHO AUTOMATU (UI State Machine)
# =============================================================================
STATE_IDLE = 0
STATE_ENTER_VERB = 1
STATE_ENTER_NOUN = 2
STATE_ENTER_PROG = 3
STATE_ENTER_DATA = 4
STATE_LAMP_TEST = 5
STATE_ERROR = 6

# =============================================================================
# 2. STANDARDNI SYSTEMOVE VERBY (Apollo AGC)
# =============================================================================
VERB_DISPLAY_DEC = 6        # V06: Jednorazove zobrazeni dat (snapshot)
VERB_MONITOR_DEC = 16       # V16: Kontinualni monitorovani dat
VERB_LOAD_R1 = 21           # V21: Zadani hodnoty do R1
VERB_LOAD_R2 = 22           # V22: Zadani hodnoty do R2
VERB_LOAD_R3 = 23           # V23: Zadani hodnoty do R3
VERB_LOAD_R1_R2 = 24        # V24: Zadani hodnot do R1 a R2
VERB_LOAD_ALL = 25          # V25: Zadani hodnot do R1, R2 a R3 (vzdy vsechny 3)
VERB_LAMP_TEST = 35         # V35: Test vsech segmentu a kontrolek
VERB_CHANGE_PROG = 37       # V37: Zmena beziciho programu (PROG)

LOAD_VERBS_REGISTERS = {
    VERB_LOAD_R1: (1,),
    VERB_LOAD_R2: (2,),
    VERB_LOAD_R3: (3,),
    VERB_LOAD_R1_R2: (1, 2),
    VERB_LOAD_ALL: (1, 2, 3),
}

# =============================================================================
# 3. PROGRAMY A REZIMY ZOBRAZENI
# =============================================================================
DEFAULT_PROG_ID = 0         # P00: Vychozi klidovy program po startu
DEFAULT_VERB_VALUE = 0
DEFAULT_NOUN_VALUE = 0

MODE_DEC = "DEC"
MODE_OCT = "OCT"

REG_INDEX_R1 = 1
REG_INDEX_R2 = 2
REG_INDEX_R3 = 3

# =============================================================================
# 4. CASOVANI SYSTEMOVE VRSTVY (ms)
# =============================================================================
MAIN_LOOP_SLEEP_MS = 1
MONITOR_PERIOD_MS = 500             # Perioda obnovy pro V16
COMP_ACTY_PULSE_MS = 120            # Kratky blik COMP ACTY pri zpracovani / tiku
VN_FLASH_PERIOD_MS = 500            # Blikani VERB + NOUN pri zadavani dat (2 Hz)
ERR_FLASH_PERIOD_MS = 300           # Blikani OPR ERR pri chybe operace
KEY_REL_FLASH_PERIOD_MS = 400       # Blikani KEY REL pri cekajicim displeji
LAMP_TEST_DURATION_MS = 5000        # Doba trvani V35 Lamp Test (~5 s)

# =============================================================================
# 5. VALIDACE VSTUPU A NAZVY KLAVES / ALARMS
# =============================================================================
VN_ENTRY_DIGITS = 2
DATA_ENTRY_DIGITS = 5
RADIX_OCTAL = 8
RADIX_DECIMAL = 10

DEC_DIGIT_CHARS = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9")
OCT_DIGIT_CHARS = ("0", "1", "2", "3", "4", "5", "6", "7")

KEY_VERB = "VERB"
KEY_NOUN = "NOUN"
KEY_ENTR = "ENTR"
KEY_CLR = "CLR"
KEY_PRO = "PRO"
KEY_KEY_REL = "KEY REL"
KEY_RSET = "RSET"
KEY_PLUS = "+"
KEY_MINUS = "-"

ALARM_OPR_ERR = "OPR ERR"
ALARM_KEY_REL = "KEY REL"
ALARM_PROG = "PROG"
ALARM_STBY = "STBY"
ALARM_TEMP = "TEMP"

# Kontrolky, ktere se maji zhasnout pri stisku RSET
RESETTABLE_ALARMS = (
    ALARM_OPR_ERR,
    ALARM_PROG,
)