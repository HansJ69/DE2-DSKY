"""
hw_config.py — Kompletni hardwarova konfigurace a konstanty pro Apollo DSKY (RPi Pico 2 W)
Vygenerovano podle hw_map.xlsx. Veskerou konfiguraci a parametry mente zde.
"""

# =============================================================================
# 1. SPI & POSUVNY REGISTR (240 bitu)
# =============================================================================
SPI_ID = 0
SPI_BAUDRATE = 1_000_000        # Hz (pri potizich se signalem snizte napr. na 500_000 nebo 100_000)
SPI_POLARITY = 0                # CPOL
SPI_PHASE = 0                   # CPHA

PIN_SHIFT_CLK = 2               # GP2 -> SPI0 SCK
PIN_SHIFT_DATA = 3              # GP3 -> SPI0 MOSI (bez MISO a CS)
PIN_SHIFT_LATCH = 20            # GP9 -> LA (Latch)

SHIFT_REG_BIT_COUNT = 240
BITS_PER_BYTE = 8
SHIFT_REG_BYTE_COUNT = SHIFT_REG_BIT_COUNT // BITS_PER_BYTE   # 30 bajtu
MAX_BIT_INDEX = SHIFT_REG_BIT_COUNT - 1                       # 239 (odesila se jako prvni)
MSB_BIT_IN_BYTE = BITS_PER_BYTE - 1                           # 7
LATCH_PULSE_US = 2              # delka pulzu na LA pinu v mikrosekundach
BIT_MASK_ONE = 1
BYTE_ZERO = 0

# =============================================================================
# 2. PWM RIZENI JASU (OE PINY)
# =============================================================================
OE_ACTIVE_LOW = True            # True = OE aktivni v LOW (bezne u 74HC595/LED driveru), False = aktivni v HIGH
PWM_FREQ_HZ = 1_000             # frekvence PWM pro rizeni jasu
PWM_MAX_DUTY_U16 = 65_535       # maximalni hodnota 16bitoveho PWM v MicroPythonu

CHANNEL_DISPLAY = "DISPLAY"
CHANNEL_ALARM = "ALARM"
CHANNEL_KEYBOARD = "KEYBOARD"
CHANNEL_ALL = "ALL"

OE_PINS = {
    CHANNEL_DISPLAY: 21,         # GP8 -> OE_DISPLAY  (bity 0-191)
    CHANNEL_ALARM: 7,           # GP7 -> OE_ALARM    (bity 192-207)
    CHANNEL_KEYBOARD: 6,        # GP6 -> OE_KEYBOARD (bity 208-239)
}

BRIGHTNESS_MIN_PERCENT = 0
BRIGHTNESS_MAX_PERCENT = 100
DEFAULT_BRIGHTNESS_PERCENT = 100

# =============================================================================
# 3. CASOVANI A VYCHOZI HODNOTY PRO BLIKANI / TEST
# =============================================================================
DEFAULT_BLINK_PERIOD_MS = 500
BLINK_HALF_DIVISOR = 2
DEFAULT_LAMP_TEST_MS = 5_000
TIME_ZERO_MS = 0

# =============================================================================
# 4. REGISTRY — LIMITY A ZNAKY
# =============================================================================
CONTROL_REG_DIGITS = 2
CONTROL_REG_MIN = 0
CONTROL_REG_MAX = 99

DATA_REG_DIGITS = 5
DATA_REG_MIN = -99_999
DATA_REG_MAX = 99_999

OCTAL_BASE = 8
OCTAL_MIN = 0
OCTAL_MAX = (OCTAL_BASE ** DATA_REG_DIGITS) - 1               # 32767 (077777 v oktalu)

SIGN_PLUS = "+"
SIGN_MINUS = "-"
CHAR_BLANK = " "
CHAR_ZERO = "0"
CHAR_TEST = "8"
CHAR_DASH = "-"
ZERO_VALUE = 0

# =============================================================================
# 5. SEDMNISEGMENTOVA ZNAKOVA SADA (bez desetine tecky)
# Bit 0 = A, Bit 1 = B, Bit 2 = C, Bit 3 = D, Bit 4 = E, Bit 5 = F, Bit 6 = G
# =============================================================================
SEG_ORDER = ("A", "B", "C", "D", "E", "F", "G")
SEVEN_SEG_OFF_MASK = 0b0000000
SEVEN_SEG_ALL_ON_MASK = 0b1111111

SEVEN_SEG_FONT = {
    "0": 0b0111111,  # A, B, C, D, E, F
    "1": 0b0000110,  # B, C
    "2": 0b1011011,  # A, B, D, E, G
    "3": 0b1001111,  # A, B, C, D, G
    "4": 0b1100110,  # B, C, F, G
    "5": 0b1101101,  # A, C, D, F, G
    "6": 0b1111101,  # A, C, D, E, F, G
    "7": 0b0000111,  # A, B, C
    "8": 0b1111111,  # A, B, C, D, E, F, G
    "9": 0b1101111,  # A, B, C, D, F, G
    "-": 0b1000000,  # G
    " ": 0b0000000,  # zhasnuto
}

# =============================================================================
# 6. BITOVE MAPY POSUVNEHO REGISTRU (presne dle hw_map.xlsx, sheet LED SHIFT REG)
# =============================================================================
def _make_digit_map(start_bit):
    """Vytvori mapu segmentu A-G pro jeden 7-segmentovy digit od start_bit."""
    return {
        seg_name: (start_bit + idx,)
        for idx, seg_name in enumerate(SEG_ORDER)
    }

# Indikator COMP ACTY (bity 0-7)
COMP_ACTY_BITS = (0, 1, 2, 3, 4, 5, 6, 7)

# Ridici registry Typ 1 (2 digity, bez znamenka): digits[0] = MSB (digit 1), digits[1] = LSB (digit 0)
CONTROL_REGISTERS_MAP = {
    "PROG": {
        "indicator": (8, 9, 10, 11),
        "digits": (
            _make_digit_map(32),    # digit 1 (desitky, MSB)
            _make_digit_map(39),    # digit 0 (jednotky, LSB)
        ),
    },
    "VERB": {
        "indicator": (12, 13, 14, 15),
        "digits": (
            _make_digit_map(46),    # digit 1 (desitky, MSB)
            _make_digit_map(53),    # digit 0 (jednotky, LSB)
        ),
    },
    "NOUN": {
        "indicator": (16, 17, 18, 19),
        "digits": (
            _make_digit_map(60),    # digit 1 (desitky, MSB)
            _make_digit_map(67),    # digit 0 (jednotky, LSB)
        ),
    },
}

# Datove registry Typ 2 (5 digitu + znamenko + LINE): digits[0] = MSB (digit 4) .. digits[4] = LSB (digit 0)
DATA_REGISTERS_MAP = {
    "R1": {
        "indicator": (20, 21, 22, 23),      # LINE 0
        "digits": (
            _make_digit_map(74),            # digit 4 (MSB)
            _make_digit_map(81),            # digit 3
            _make_digit_map(88),            # digit 2
            _make_digit_map(95),            # digit 1
            _make_digit_map(102),           # digit 0 (LSB)
        ),
        "sign_plus": (109, 111),            # svisle segmenty '+'
        "sign_minus": (110,),               # vodorovny segment '-' (pro '+' sviti oba)
    },
    "R2": {
        "indicator": (24, 25, 26, 27),      # LINE 1
        "digits": (
            _make_digit_map(112),           # digit 4 (MSB)
            _make_digit_map(119),           # digit 3
            _make_digit_map(126),           # digit 2
            _make_digit_map(133),           # digit 1
            _make_digit_map(140),           # digit 0 (LSB)
        ),
        "sign_plus": (147, 149),
        "sign_minus": (148,),
    },
    "R3": {
        "indicator": (28, 29, 30, 31),      # LINE 2
        "digits": (
            _make_digit_map(150),           # digit 4 (MSB)
            _make_digit_map(157),           # digit 3
            _make_digit_map(164),           # digit 2
            _make_digit_map(171),           # digit 1
            _make_digit_map(178),           # digit 0 (LSB)
        ),
        "sign_plus": (185, 187),
        "sign_minus": (186,),
    },
}

# Alarmove kontrolky (OE_ALARM, bity 193-206)
ALARMS_MAP = {
    # Levy sloupec (zdola nahoru)
    "NO DAP":       (193,),
    "PRIO DISP":    (194,),
    "OPR ERR":      (195,),
    "KEY REL":      (196,),
    "STBY":         (197,),
    "NO ATT":       (198,),
    "UPLINK ACTY":  (199,),
    # Pravy sloupec (shora dolu)
    "TEMP":         (200,),
    "GIMBAL LOCK":  (201,),
    "PROG":         (202,),
    "RESTART":      (203,),
    "TRACKER":      (204,),
    "ALT":          (205,),
    "VEL":          (206,),
}

# Podsviceni jednotlivych tlacitek (OE_KEYBOARD, bity 208-239)
KEY_LEDS_MAP = {
    "7":      (208,),
    "8":      (209,),
    "4":      (210,),
    "5":      (211,),
    "1":      (212,),
    "0":      (219,),
    "MINUS":  (220,),
    "NOUN":   (221,),
    "VERB":   (222,),
    "PLUS":   (223,),
    "CLR":    (224,),
    "ENTR":   (225,),
    "PRO":    (226,),
    "RSET":   (227,),
    "KEYREL": (228,),
    "6":      (236,),
    "3":      (237,),
    "2":      (238,),
    "9":      (239,),
}

# =============================================================================
# 7. MATICE TLACITEK (4 radky x 5 sloupcu, dle hw_map.xlsx)
# =============================================================================
KEYPAD_ROW_PINS = (13, 12, 11, 10)          # Y0, Y1, Y2, Y3
KEYPAD_COL_PINS = (15, 14, 16, 18, 17)      # X0, X1, X2, X3, X4

KEYPAD_ACTIVE_LOW = True        # True = sloupce maji PULL_UP, aktivni radek jde do LOW
KEYPAD_DEBOUNCE_MS = 25         # cas potlaceni zakmitu v ms
KEYPAD_MAX_EVENTS = 32          # maximalni delka FIFO fronty udalosti
KEYPAD_SETTLE_US = 5            # kratka prodleva pro ustaleni signalu radku v us

KEYPAD_MAP = (
    # X0      X1       X2    X3     X4
    ("PLUS",  "7",     "8",  "9",   "CLR"),     # Y0
    ("VERB",  "MINUS", "5",  "PRO", "ENTR"),    # Y1
    ("NOUN",  "4",     None, "6",   "RSET"),    # Y2 (X2 neni osazeno)
    ("0",     "1",     "2",  "3",   "KEYREL"),  # Y3
)

# =============================================================================
# 8. OSTATNI SBĚRNICE (rezerva pro cidla / ladeni dle PINOUT)
# =============================================================================
PIN_I2C_SDA = 4                 # GP4
PIN_I2C_SCL = 5                 # GP5
PIN_UART_TX = 0                 # GP0
PIN_UART_RX = 1                 # GP1

# --- I2C sbernice ---
I2C_ID = 0
I2C_FREQ = 400_000

# HTU21D (teplota + vlhkost)
HTU21D_ADDR = 0x40
HTU21D_POLL_PERIOD_MS = 1000
HTU21D_MEAS_TIME_MS = 55        # bezpecna rezerva pro 14bit/12bit prevod

# MPU-6050 (gyroskop + akcelerometr)
MPU6050_ADDR = 0x68
MPU6050_POLL_PERIOD_MS = 20     # 50 Hz

# QMC5883P (3osy magnetometr)
QMC5883P_ADDR = 0x2C
QMC5883P_POLL_PERIOD_MS = 50    # 20 Hz

# --- UART (GPS NEO-6M) ---
UART_ID = 0
GPS_BAUDRATE = 9600
GPS_RX_BUF_SIZE = 256