"""
sys_config.py — Systemove konstanty pro Apollo DSKY firmware.
Obsahuje standardni kody Verbu, globani senzorove Nouny, stavy automatu a casovani.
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
# Zobrazeni dat (jednorazovy snimek)
VERB_DISPLAY_OCT_R1 = 1         # V01: Oktalove R1
VERB_DISPLAY_OCT_R2 = 2         # V02: Oktalove R2
VERB_DISPLAY_OCT_R3 = 3         # V03: Oktalove R3
VERB_DISPLAY_OCT_R1_R2 = 4      # V04: Oktalove R1 a R2
VERB_DISPLAY_OCT_R1_R3 = 5      # V05: Oktalove R1 a R3
VERB_DISPLAY_DEC = 6            # V06: Desitkove R1, R2, R3
VERB_DISPLAY_DP = 7             # V07: Desitkove s dvojitou presnosti (DP) v R1 a R2

# Kontinualni monitorovani dat
VERB_MONITOR_OCT_R1 = 11        # V11: Monitor oktalove R1
VERB_MONITOR_OCT_R2 = 12        # V12: Monitor oktalove R2
VERB_MONITOR_OCT_R3 = 13        # V13: Monitor oktalove R3
VERB_MONITOR_OCT_R1_R2 = 14     # V14: Monitor oktalove R1 a R2
VERB_MONITOR_OCT_R1_R3 = 15     # V15: Monitor oktalove R1 a R3
VERB_MONITOR_DEC = 16           # V16: Monitor desitkove R1, R2, R3
VERB_MONITOR_DP = 17            # V17: Monitor desitkove s dvojitou presnosti (DP) v R1 a R2

# Zadani dat (Load)
VERB_LOAD_R1 = 21               # V21: Zadani hodnoty do R1
VERB_LOAD_R2 = 22               # V22: Zadani hodnoty do R2
VERB_LOAD_R3 = 23               # V23: Zadani hodnoty do R3
VERB_LOAD_R1_R2 = 24            # V24: Zadani hodnot do R1 a R2
VERB_LOAD_ALL = 25              # V25: Zadani hodnot do R1, R2 a R3

# Systemove a ridici prikazy
VERB_FIXED_MEM = 27             # V27: Zobrazeni pevne pameti (kontrola ROM / verze)
VERB_RECYCLE = 32               # V32: Recyklovat program (navrat na zacatek kroku)
VERB_PROCEED = 33               # V33: Pokracovat (Proceed) bez zadavani dat
VERB_TERMINATE = 34             # V34: Ukoncit aktualni operaci / monitoring
VERB_LAMP_TEST = 35             # V35: Test vsech segmentu a kontrolek
VERB_FRESH_START = 36           # V36: Cerstvy start pocitace (mekky restart do P00)
VERB_CHANGE_PROG = 37           # V37: Zmena beziciho programu (PROG)

# Mapovani zobrazovacich a monitorovacich Verbu: verb -> (rezim, cilove_registry)
MODE_DEC = "DEC"
MODE_OCT = "OCT"
MODE_DP = "DP"

DISPLAY_VERBS_SPEC = {
    VERB_DISPLAY_OCT_R1: (MODE_OCT, (1,)),
    VERB_DISPLAY_OCT_R2: (MODE_OCT, (2,)),
    VERB_DISPLAY_OCT_R3: (MODE_OCT, (3,)),
    VERB_DISPLAY_OCT_R1_R2: (MODE_OCT, (1, 2)),
    VERB_DISPLAY_OCT_R1_R3: (MODE_OCT, (1, 3)),
    VERB_DISPLAY_DEC: (MODE_DEC, (1, 2, 3)),
    VERB_DISPLAY_DP: (MODE_DP, (1, 2)),
}

MONITOR_VERBS_SPEC = {
    VERB_MONITOR_OCT_R1: (MODE_OCT, (1,)),
    VERB_MONITOR_OCT_R2: (MODE_OCT, (2,)),
    VERB_MONITOR_OCT_R3: (MODE_OCT, (3,)),
    VERB_MONITOR_OCT_R1_R2: (MODE_OCT, (1, 2)),
    VERB_MONITOR_OCT_R1_R3: (MODE_OCT, (1, 3)),
    VERB_MONITOR_DEC: (MODE_DEC, (1, 2, 3)),
    VERB_MONITOR_DP: (MODE_DP, (1, 2)),
}

LOAD_VERBS_REGISTERS = {
    VERB_LOAD_R1: (1,),
    VERB_LOAD_R2: (2,),
    VERB_LOAD_R3: (3,),
    VERB_LOAD_R1_R2: (1, 2),
    VERB_LOAD_ALL: (1, 2, 3),
}

# =============================================================================
# 3. GLOBALNI SYSTEMOVE A SENZOROVE NOUNY (dostupne ve vsech programech)
# =============================================================================
# System a diagnostika (N50-N53)
NOUN_SYS_HW_STATUS = 50         # R1=I2C maska (OCT), R2=GPS fix, R3=GPS satelity
NOUN_SYS_BRIGHTNESS = 51        # R1=DISPLAY %, R2=ALARM %, R3=KEYBOARD % (cteni i V21-V25)
NOUN_SYS_UPTIME = 52            # R1=hodiny, R2=minuty, R3=sekundy od startu Pica
NOUN_SYS_PROG_UPTIME = 53       # R1=hodiny, R2=minuty, R3=sekundy od startu programu

# GPS NEO-6M (N60-N65)
NOUN_GPS_POS = 60               # R1=lat (*100), R2=lon (*100), R3=vyska (m)
NOUN_GPS_LAT_DP = 61            # R1+R2=lat DP (*100000), R3=satelity
NOUN_GPS_LON_DP = 62            # R1+R2=lon DP (*100000), R3=satelity
NOUN_GPS_MOTION = 63            # R1=rychlost (km/h *10), R2=kurz (deg *10), R3=vyska (m)
NOUN_GPS_TIME = 64              # R1=UTC hodina, R2=UTC minuta, R3=UTC sekunda
NOUN_GPS_DATE = 65              # R1=UTC den, R2=UTC mesic, R3=UTC rok

# Teplomer a vlhkomer HTU21D (N70-N71)
NOUN_HTU_ENV = 70               # R1=teplota (C *100), R2=vlhkost (% *100), R3=teplota MPU (C *100)
NOUN_HTU_RAW = 71               # R1=temp_raw, R2=humidity_raw, R3=is_ready (0/1)

# Akcelerometr a gyroskop MPU-6050 (N80-N82)
NOUN_MPU_ACCEL = 80             # R1=ax (mg), R2=ay (mg), R3=az (mg)
NOUN_MPU_GYRO = 81              # R1=gx (deg/s *10), R2=gy (deg/s *10), R3=gz (deg/s *10)
NOUN_MPU_TOTAL = 82             # R1=celkove g (mg), R2=teplota MPU (C *100), R3=celkove gyro (deg/s *10)

# Magnetometr QMC5883P (N90-N91)
NOUN_MAG_XYZ = 90               # R1=mx (uT *10), R2=my (uT *10), R3=mz (uT *10)
NOUN_MAG_HEADING = 91           # R1=azimut (deg *10), R2=celkove pole (uT *10), R3=raw X

BUILTIN_READABLE_NOUNS = (
    NOUN_SYS_HW_STATUS,
    NOUN_SYS_BRIGHTNESS,
    NOUN_SYS_UPTIME,
    NOUN_SYS_PROG_UPTIME,
    NOUN_GPS_POS,
    NOUN_GPS_LAT_DP,
    NOUN_GPS_LON_DP,
    NOUN_GPS_MOTION,
    NOUN_GPS_TIME,
    NOUN_GPS_DATE,
    NOUN_HTU_ENV,
    NOUN_HTU_RAW,
    NOUN_MPU_ACCEL,
    NOUN_MPU_GYRO,
    NOUN_MPU_TOTAL,
    NOUN_MAG_XYZ,
    NOUN_MAG_HEADING,
)

BUILTIN_WRITABLE_NOUNS = {
    NOUN_SYS_BRIGHTNESS: (
        VERB_LOAD_R1,
        VERB_LOAD_R2,
        VERB_LOAD_R3,
        VERB_LOAD_R1_R2,
        VERB_LOAD_ALL,
    ),
}

# =============================================================================
# 4. PROGRAMY, ROM VERZE A REZIMY ZOBRAZENI
# =============================================================================
DEFAULT_PROG_ID = 0             # P00: Vychozi klidovy program po startu
DEFAULT_VERB_VALUE = 0
DEFAULT_NOUN_VALUE = 0
ROM_VERSION_OCT = 0o00104       # Hodnota zobrazovana v R3 pri V27 (Fixed Memory)

REG_INDEX_R1 = 1
REG_INDEX_R2 = 2
REG_INDEX_R3 = 3

# =============================================================================
# 5. CASOVANI SYSTEMOVE VRSTVY (ms)
# =============================================================================
MAIN_LOOP_SLEEP_MS = 1
MONITOR_PERIOD_MS = 500             # Perioda obnovy pro V11-V17
COMP_ACTY_PULSE_MS = 120            # Kratky blik COMP ACTY pri zpracovani / tiku
VN_FLASH_PERIOD_MS = 500            # Blikani VERB + NOUN pri zadavani dat (2 Hz)
ERR_FLASH_PERIOD_MS = 300           # Blikani OPR ERR pri chybe operace
KEY_REL_FLASH_PERIOD_MS = 400       # Blikani KEY REL pri cekajicim displeji
LAMP_TEST_DURATION_MS = 5000        # Doba trvani V35 Lamp Test (~5 s)

# =============================================================================
# 6. VALIDACE VSTUPU A NAZVY KLAVES / ALARMS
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