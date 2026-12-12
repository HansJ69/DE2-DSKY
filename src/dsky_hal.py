"""
dsky_hal.py — Hlavni fasada HAL pro Apollo DSKY (RPi Pico 2 W).
Vlastni SPI rozhrani, 240bitovy buffer, Latch, 3x PWM pro OE okruhy,
vsechny registry, alarmy, podsviceni klavesnice, KeypadMatrix,
vestavenou LED a senzory (HTU21D, MPU6050, QMC5883P, GPS NEO-6M).
"""

import time
from machine import Pin, SPI, PWM, I2C, UART
import hw_config as cfg
from dsky_elements import (
    Segment,
    Digit,
    ControlRegister,
    DataRegister,
    OnboardLED,
    HTU21D,
    MPU6050,
    QMC5883P,
    GPS_NEO6M,
)
from dsky_keypad import KeypadMatrix, EventType

class DSKY_HAL:
    """Hlavni vstupni bod hardwarove abstrakcni vrstvy DSKY."""

    def __init__(
        self,
        spi_baudrate=cfg.SPI_BAUDRATE,
        pwm_freq=cfg.PWM_FREQ_HZ,
        oe_active_low=cfg.OE_ACTIVE_LOW,
        i2c_freq=cfg.I2C_FREQ,
        gps_baudrate=cfg.GPS_BAUDRATE,
    ):
        self._oe_active_low = bool(oe_active_low)

        # 240bitovy (30bajtovy) framebuffer: bit 239 = MSB _buffer[0], bit 0 = LSB _buffer[29]
        self._buffer = bytearray(cfg.SHIFT_REG_BYTE_COUNT)
        self._dirty = True

        # Inicializace hardwaroveho SPI (bez MISO a bez CS)
        self._spi = SPI(
            cfg.SPI_ID,
            baudrate=int(spi_baudrate),
            polarity=cfg.SPI_POLARITY,
            phase=cfg.SPI_PHASE,
            sck=Pin(cfg.PIN_SHIFT_CLK),
            mosi=Pin(cfg.PIN_SHIFT_DATA),
        )
        self._latch_pin = Pin(cfg.PIN_SHIFT_LATCH, Pin.OUT, value=cfg.BYTE_ZERO)

        # Inicializace PWM na OE pinech pro rizeni jasu okruhu
        self._oe_pwm = {}
        self._brightness = {}
        for channel, pin_num in cfg.OE_PINS.items():
            pwm = PWM(Pin(pin_num))
            pwm.freq(int(pwm_freq))
            self._oe_pwm[channel] = pwm
            self._brightness[channel] = cfg.DEFAULT_BRIGHTNESS_PERCENT
            self.set_brightness(channel, cfg.DEFAULT_BRIGHTNESS_PERCENT)

        # Vestavena LED na RPi Pico 2 W
        self.led = OnboardLED()

        # Vytvoreni vsech logickych objektu z hw_config.py
        self.comp_acty = Segment("COMP ACTY", cfg.COMP_ACTY_BITS, self._set_bits)

        self.prog = self._build_control_register("PROG")
        self.verb = self._build_control_register("VERB")
        self.noun = self._build_control_register("NOUN")

        self.r1 = self._build_data_register("R1")
        self.r2 = self._build_data_register("R2")
        self.r3 = self._build_data_register("R3")

        self._registers = (self.prog, self.verb, self.noun, self.r1, self.r2, self.r3)

        self.alarms = {
            name: Segment(name, bits, self._set_bits)
            for name, bits in cfg.ALARMS_MAP.items()
        }

        self.key_leds = {
            name: Segment("KEY_" + name, bits, self._set_bits)
            for name, bits in cfg.KEY_LEDS_MAP.items()
        }

        # Matice tlacitek
        self.keypad = KeypadMatrix()

        # Sdilena I2C sbernice a senzory
        self._i2c = I2C(
            cfg.I2C_ID,
            sda=Pin(cfg.PIN_I2C_SDA),
            scl=Pin(cfg.PIN_I2C_SCL),
            freq=int(i2c_freq),
        )
        self.htu = None
        self.mpu = None
        self.mag = None
        self.init_i2c_sensors()

        # UART a GPS modul
        self._uart = UART(
            cfg.UART_ID,
            baudrate=int(gps_baudrate),
            tx=Pin(cfg.PIN_UART_TX),
            rx=Pin(cfg.PIN_UART_RX),
            rxbuf=cfg.GPS_RX_BUF_SIZE,
        )
        self.gps = GPS_NEO6M(self._uart)

        # Casovac pro automaticke ukonceni lamp_test (volitelne)
        self._lamp_test_end_ms = None

        # Prvni zapis cisteho (zhasnuteho) stavu do posuvneho registru
        self._flush_spi()

    # -------------------------------------------------------------------------
    # Inicializace a sprava I2C senzoru
    # -------------------------------------------------------------------------
    def _try_init_i2c_sensor(self, sensor_cls):
        """Bezpecne inicializuje I2C senzor; pokud neni pripojen, vrati None."""
        try:
            return sensor_cls(self._i2c)
        except OSError:
            return None

    def init_i2c_sensors(self):
        """Inicializuje (nebo znovu inicializuje) vsechny I2C senzory na sbernici."""
        self.htu = self._try_init_i2c_sensor(HTU21D)
        self.mpu = self._try_init_i2c_sensor(MPU6050)
        self.mag = self._try_init_i2c_sensor(QMC5883P)

    def scan_i2c(self):
        """Vrati seznam detekovanych I2C adres na sbernici (uzitecne pro ladeni)."""
        return self._i2c.scan()

    # -------------------------------------------------------------------------
    # Konstrukce registru z mapy
    # -------------------------------------------------------------------------
    def _build_digits(self, reg_name, digits_spec):
        digits = []
        for d_idx, seg_map in enumerate(digits_spec):
            segments = {
                seg_name: Segment(
                    "{}_D{}_{}".format(reg_name, d_idx, seg_name),
                    bits,
                    self._set_bits,
                )
                for seg_name, bits in seg_map.items()
            }
            digits.append(Digit("{}_D{}".format(reg_name, d_idx), segments))
        return digits

    def _build_control_register(self, reg_name):
        spec = cfg.CONTROL_REGISTERS_MAP[reg_name]
        indicator = Segment(reg_name + "_IND", spec["indicator"], self._set_bits)
        digits = self._build_digits(reg_name, spec["digits"])
        return ControlRegister(reg_name, digits, indicator)

    def _build_data_register(self, reg_name):
        spec = cfg.DATA_REGISTERS_MAP[reg_name]
        indicator = Segment(reg_name + "_LINE", spec["indicator"], self._set_bits)
        digits = self._build_digits(reg_name, spec["digits"])
        sign_plus = Segment(reg_name + "_SIGN_PLUS", spec["sign_plus"], self._set_bits)
        sign_minus = Segment(reg_name + "_SIGN_MINUS", spec["sign_minus"], self._set_bits)
        return DataRegister(reg_name, digits, indicator, sign_plus, sign_minus)

    # -------------------------------------------------------------------------
    # Nizkourovnove ovladani 240bitoveho bufferu a SPI
    # -------------------------------------------------------------------------
    def _set_bits(self, bits, state):
        """Zapise hodnotu state na zadane bitove pozice (0-239) v SPI bufferu.
        Bit 239 se odesila jako prvni (MSB _buffer[0]), bit 0 jako posledni (LSB _buffer[29]).
        """
        for bit_idx in bits:
            inv_idx = cfg.MAX_BIT_INDEX - bit_idx
            byte_idx = inv_idx // cfg.BITS_PER_BYTE
            bit_pos = cfg.MSB_BIT_IN_BYTE - (inv_idx % cfg.BITS_PER_BYTE)
            mask = cfg.BIT_MASK_ONE << bit_pos

            if state:
                new_byte = self._buffer[byte_idx] | mask
            else:
                new_byte = self._buffer[byte_idx] & (~mask)

            if new_byte != self._buffer[byte_idx]:
                self._buffer[byte_idx] = new_byte
                self._dirty = True

    def _flush_spi(self):
        """Odesle 30 bajtu bufferu po SPI a potvrdi je pulzem na LA (Latch)."""
        self._spi.write(self._buffer)
        self._latch_pin.value(cfg.BIT_MASK_ONE)
        time.sleep_us(cfg.LATCH_PULSE_US)
        self._latch_pin.value(cfg.BYTE_ZERO)
        self._dirty = False

    # -------------------------------------------------------------------------
    # Hlavni neblokujici servisni smycka
    # -------------------------------------------------------------------------
    def update(self):
        """Volejte v kazdem pruchodu hlavni smycky.
        Skenuje klavesnici, aktualizuje blikani/casovace, vycita senzory a GPS,
        a pri zmene displeje odesle data po SPI.
        """
        now_ms = time.ticks_ms()

        self.keypad.scan(now_ms)
        self.led.update(now_ms)

        if self._lamp_test_end_ms is not None:
            if time.ticks_diff(now_ms, self._lamp_test_end_ms) >= cfg.TIME_ZERO_MS:
                self._lamp_test_end_ms = None
                self.clear_all()

        self.comp_acty.update(now_ms)

        for reg in self._registers:
            reg.update(now_ms)

        for alarm in self.alarms.values():
            alarm.update(now_ms)

        for led in self.key_leds.values():
            led.update(now_ms)

        # Neblokujici aktualizace I2C senzoru (odolna proti vypadku vodice)
        if self.htu is not None:
            try:
                self.htu.update(now_ms)
            except OSError:
                pass

        if self.mpu is not None:
            try:
                self.mpu.update(now_ms)
            except OSError:
                pass

        if self.mag is not None:
            try:
                self.mag.update(now_ms)
            except OSError:
                pass

        # Neblokujici cteni NMEA vet z GPS
        self.gps.update(now_ms)

        if self._dirty:
            self._flush_spi()

    # -------------------------------------------------------------------------
    # Rizeni jasu (PWM na OE pinech)
    # -------------------------------------------------------------------------
    def set_brightness(self, channel, percent):
        """Nastavi jas kanalu ('DISPLAY', 'ALARM', 'KEYBOARD', nebo 'ALL') v rozsahu 0-100 %."""
        clamped = max(cfg.BRIGHTNESS_MIN_PERCENT, min(cfg.BRIGHTNESS_MAX_PERCENT, int(percent)))

        if channel == cfg.CHANNEL_ALL:
            for ch in self._oe_pwm:
                self.set_brightness(ch, clamped)
            return

        if channel not in self._oe_pwm:
            raise KeyError("Neznamy kanal jasu: {!r}".format(channel))

        self._brightness[channel] = clamped
        duty = (clamped * cfg.PWM_MAX_DUTY_U16) // cfg.BRIGHTNESS_MAX_PERCENT
        if self._oe_active_low:
            duty = cfg.PWM_MAX_DUTY_U16 - duty

        self._oe_pwm[channel].duty_u16(duty)

    def get_brightness(self, channel):
        """Vrati aktualne nastaveny jas zadaneho kanalu (0-100 %)."""
        if channel not in self._brightness:
            raise KeyError("Neznamy kanal jasu: {!r}".format(channel))
        return self._brightness[channel]

    # -------------------------------------------------------------------------
    # Hromadne operace s panelem
    # -------------------------------------------------------------------------
    def set_all_key_leds(self, state):
        """Zapne nebo vypne podsviceni vsech 19 tlacitek."""
        for led in self.key_leds.values():
            led.set(state)

    def clear_all(self):
        """Zhasne cely panel (registry, alarmy, COMP ACTY, klavesnici, LED) a zrusi casovace."""
        self._lamp_test_end_ms = None
        self.led.off()
        self.comp_acty.off()
        for reg in self._registers:
            reg.clear(keep_indicator=False)
        for alarm in self.alarms.values():
            alarm.off()
        self.set_all_key_leds(False)

    def lamp_test(self, duration_ms=cfg.DEFAULT_LAMP_TEST_MS):
        """Rozsviti cely panel pro V35 Lamp Test. Po duration_ms panel zhasne (None = bez limitu)."""
        self.led.on()
        self.comp_acty.on()
        for reg in self._registers:
            reg.test()
        for alarm in self.alarms.values():
            alarm.on()
        self.set_all_key_leds(True)

        if duration_ms is not None and duration_ms > cfg.TIME_ZERO_MS:
            self._lamp_test_end_ms = time.ticks_add(time.ticks_ms(), int(duration_ms))
        else:
            self._lamp_test_end_ms = None

    def diag_bit_walk(self, step_ms=50, hold_all_ms=2000, accumulate=True):
        """Diagnosticky blokujici test 240bitoveho posuvneho registru (ukradne hlavni smycku).
        
        Parametry:
            step_ms (int): Cas v ms mezi jednotlivymi bity.
            hold_all_ms (int): Cas v ms, po ktery zustane na konci rozsviceny cely registr.
            accumulate (bool):

                True  -> postupne plneni (100..., 110..., 111... az vse sviti)
                False -> bezici bod (100..., 010..., 001..., na konci se rozsviti vse)
        """
        total_bits = cfg.MAX_BIT_INDEX + 1

        # 1. Vycisteni bufferu a fyzicky zapis do registru
        for i in range(len(self._buffer)):
            self._buffer[i] = cfg.BYTE_ZERO
        self._flush_spi()

        # 2. Postupne prochazeni vsech 240 bitu (od 0 do 239)
        for bit_idx in range(total_bits):
            if not accumulate and bit_idx > 0:
                self._set_bits((bit_idx - 1,), False)

            self._set_bits((bit_idx,), True)
            self._flush_spi()
            time.sleep_ms(int(step_ms))

        # 3. Pokud sel bezici bod, na zaver rozsvitime vsechny bity najednou
        if not accumulate:
            self._set_bits(range(total_bits), True)
            self._flush_spi()

        # 4. Podrzeni plne rozsviceneho registru po zadanou dobu
        if hold_all_ms > 0:
            time.sleep_ms(int(hold_all_ms))

        # 5. Uklid - navrat do cisteho stavu (odpovida logickemu stavu objektu)
        self.clear_all()
        self._flush_spi()

    # -------------------------------------------------------------------------
    # Pohodlny pristup k udalostem klavesnice
    # -------------------------------------------------------------------------
    def get_key_events(self):
        """Vrati vsechny cekajici udalosti klavesnice a frontu vyprazdni."""
        return self.keypad.get_events()

    def pop_key_event(self):
        """Vrati nejstarsi udalost klavesnice, nebo None."""
        return self.keypad.pop_event()

    # -------------------------------------------------------------------------
    # Rozhrani pro webovy panel (cteni stavu a vstrikovani klaves)
    # -------------------------------------------------------------------------
    def get_panel_state(self):
        """Vrati aktualni fyzicky stav celni desky (bez podsviceni klavesnice)."""
        return {
            "comp_acty": self.comp_acty.get_state(),
            "prog": self.prog.get_panel_state(),
            "verb": self.verb.get_panel_state(),
            "noun": self.noun.get_panel_state(),
            "r1": self.r1.get_panel_state(),
            "r2": self.r2.get_panel_state(),
            "r3": self.r3.get_panel_state(),
            "alarms": {name: seg.get_state() for name, seg in self.alarms.items()},
        }

    def inject_key(self, key, pressed=True):
        """Vlozi udalost stisku nebo uvolneni klavesy do fronty klavesnice."""
        ev_type = EventType.KEY_DOWN if pressed else EventType.KEY_UP
        self.keypad.inject_event(key, ev_type)