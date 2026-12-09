# 3. Referenční příručka HAL vrstvy (`DSKY_HAL`)
 
Hardwarová abstrakční vrstva (`dsky_hal.py`, `dsky_elements.py`, `dsky_keypad.py`) je uvnitř programů dostupná jako atribut **`self.hal`**.

Veškeré změny na displeji, LED kontrolkách a podsvícení kláves jsou **neblokující** – zapisují se do 240bitového framebufferu v RAM a fyzicky se po SPI odešlou automaticky na konci každého průchodu hlavní smyčky (`hal.update()`).

---

## 3.1 Přehled objektů v `self.hal`

| Atribut v `self.hal` | Třída | Popis |
| :--- | :--- | :--- |
| `self.hal.prog` | `ControlRegister` | 2místný registr `PROG` (`00`–`99`) + popisek `PROG`. |
| `self.hal.verb` | `ControlRegister` | 2místný registr `VERB` (`00`–`99`) + popisek `VERB`. |
| `self.hal.noun` | `ControlRegister` | 2místný registr `NOUN` (`00`–`99`) + popisek `NOUN`. |
| `self.hal.r1` | `DataRegister` | 5místný registr `R1` (`-99999`..`+99999`) + znaménko + vodorovná čára. |
| `self.hal.r2` | `DataRegister` | 5místný registr `R2` (`-99999`..`+99999`) + znaménko + vodorovná čára. |
| `self.hal.r3` | `DataRegister` | 5místný registr `R3` (`-99999`..`+99999`) + znaménko + vodorovná čára. |
| `self.hal.comp_acty` | `Segment` | Indikátor `COMP ACTY` v levém horním rohu. |
| `self.hal.alarms` | `dict[str, Segment]` | Slovník 14 stavových kontrolek (alarmů). |
| `self.hal.key_leds` | `dict[str, Segment]` | Slovník 19 podsvícení jednotlivých kláves. |
| `self.hal.led` | `OnboardLED` | Vestavěná zelená LED přímo na desce RPi Pico 2 W. |
| `self.hal.keypad` | `KeypadMatrix` | Obsluha matice tlačítek $4 \times 5$. |
| `self.hal.htu` | `HTU21D \| None` | Teploměr a vlhkoměr (`None`, pokud není připojen). |
| `self.hal.mpu` | `MPU6050 \| None` | 6osý akcelerometr a gyroskop (`None`, pokud není připojen). |
| `self.hal.mag` | `QMC5883P \| None` | 3osý magnetometr (`None`, pokud není připojen). |
| `self.hal.gps` | `GPS_NEO6M` | UART přijímač a NMEA parser pro GPS modul. |

---

## 3.2 Ovládání jasu a celého panelu

### `self.hal.set_brightness(channel, percent)`
Nastaví jas vybraného okruhu pomocí PWM na pinech `OE`.
* **Parametry:**
  * `channel` (`str`) – `"DISPLAY"`, `"ALARM"`, `"KEYBOARD"`, nebo `"ALL"`.
  * `percent` (`int`) – jas v procentech `0` až `100`.

### `self.hal.get_brightness(channel)`
* **Parametry:** `channel` (`str`) – `"DISPLAY"`, `"ALARM"`, nebo `"KEYBOARD"`.
* **Návratová hodnota:** `int` (`0`–`100`).

### `self.hal.set_all_key_leds(state)`
Zapne (`True`) nebo vypne (`False`) podsvícení všech 19 tlačítek najednou.

### `self.hal.clear_all()`
Zhasne celý panel (všechny registry, alarmy, `COMP ACTY`, podsvícení kláves i vestavěnou LED) a zruší běžící časovače.

---

## 3.3 Práce s jednotlivými LED prvky (`Segment` a `OnboardLED`)

Tuto sadu metod sdílí:
* `self.hal.comp_acty`
* `self.hal.led`
* `self.hal.alarms["NAZEV"]` (klíče: `"NO DAP"`, `"PRIO DISP"`, `"OPR ERR"`, `"KEY REL"`, `"STBY"`, `"NO ATT"`, `"UPLINK ACTY"`, `"TEMP"`, `"GIMBAL LOCK"`, `"PROG"`, `"RESTART"`, `"TRACKER"`, `"ALT"`, `"VEL"`)
* `self.hal.key_leds["KLAVESA"]` (klíče: `"0"`–`"9"`, `"PLUS"`, `"MINUS"`, `"VERB"`, `"NOUN"`, `"CLR"`, `"ENTR"`, `"PRO"`, `"RSET"`, `"KEYREL"`)

| Metoda | Parametry | Popis |
| :--- | :--- | :--- |
| `.on(duration_ms=None)` | `duration_ms` (`int \| None`) | Rozsvítí LED. Pokud je zadáno `duration_ms`, po uplynutí času sama zhasne. |
| `.off()` | – | Zhasne LED a zruší případné blikání nebo časovač. |
| `.set(state, duration_ms=None)` | `state` (`bool`), `duration_ms` (`int \| None`) | Nastaví stav `True`/`False`, volitelně s automatickým přepnutím po `duration_ms`. |
| `.toggle()` | – | Přepne aktuální stav LED na opačný. |
| `.blink(period_ms=500, duration_ms=None)` | `period_ms` (`int`), `duration_ms` (`int \| None`) | Spustí neblokující blikání s periodou `period_ms`. Volitelně se po `duration_ms` zastaví a zhasne. |
| `.stop_blink(final_state=False)` | `final_state` (`bool`) | Zastaví blikání a nastaví LED do `final_state`. |
| `.get_state()` | – | Vrátí `bool` – aktuální fyzický stav LED. |

**Příklad – rozsvícení klávesy `PRO` a blikání `COMP ACTY`:**
```python
self.hal.key_leds["PRO"].on()
self.hal.comp_acty.blink(period_ms=300, duration_ms=1500)
```

---

## 3.4 Práce s registry (`ControlRegister` a `DataRegister`)

### Společné metody pro všechny registry (`prog`, `verb`, `noun`, `r1`, `r2`, `r3`)

* `.clear(keep_indicator=True)` – Zhasne číslice. Pokud je `keep_indicator=False`, zhasne i popisek/čáru registru.
* `.set_indicator(state, duration_ms=None)` – Zapne/vypne popisek (`PROG`, `VERB`, `NOUN`) nebo vodorovnou čáru (`R1`–`R3`).
* `.blink(period_ms=500, include_indicator=False)` – Rozbliká obsah registru.
* `.stop_blink()` – Zastaví blikání registru.
* `.get_value()` – Vrátí poslední nastavenou číselnou hodnotu (`int` nebo `None`).
* `.get_digit(index)` – Vrátí instanci `Digit` na pozici `index` (`0` = nejlevější číslice / MSB). Na objektu `Digit` lze volat `.set_char(ch)`, `.set_raw_mask(mask)`, `.blink()`, nebo `.get_segment("A".."G")` pro ovládání jednotlivých segmentů.

### Specifické metody pro `ControlRegister` (`prog`, `verb`, `noun`)

* `.set_value(value, leading_zeros=True)` – Nastaví číslo `0`–`99` (nebo `None` pro zhasnutí).
* `.set_text(text)` – Nastaví 1 až 2 znaky zleva (povoleno: `'0'`–`'9'`, `'-'`, `' '`).

### Specifické metody pro `DataRegister` (`r1`, `r2`, `r3`)
*(Poznámka: Pro zápis do `R1`–`R3` z programu preferuj `self.sys.show_registers()`, aby nedošlo ke kolizi, když operátor zrovna píše příkaz.)*

* `.set_value(value, leading_zeros=True, show_plus=True)` – Nastaví číslo `-99999` až `+99999` (nebo `None` pro zhasnutí).
* `.set_octal(value, leading_zeros=True)` – Zobrazí oktalové číslo `0` až `32767` (`00000` až `77777`) bez znaménka.
* `.set_sign(sign)` – Nastaví znaménko (`'+'`, `'-'`, nebo `None`).

---

## 3.5 Senzory a GPS

Všechny senzory jsou aktualizovány automaticky na pozadí při každém volání `hal.update()`. Následující metody pouze okamžitě vrací poslední naměřené hodnoty z paměti (nečekají na sběrnici).

### 1. Teploměr a vlhkoměr `HTU21D` (`self.hal.htu`)
*Pozor: Pokud senzor není připojen na I2C, `self.hal.htu` je `None`.*

| Metoda | Návratová hodnota | Popis |
| :--- | :--- | :--- |
| `.is_ready()` | `bool` | `True`, pokud už proběhlo alespoň jedno platné měření teploty i vlhkosti. |
| `.get_temp()` | `float \| None` | Teplota ve stupních Celsia ($^\circ\text{C}$). |
| `.get_humidity()` | `float \| None` | Relativní vlhkost v procentech (`0.0`–`100.0` %). |
| `.get_all()` | `dict` | Slovník `{"temp_c": float, "humidity_rh": float}`. |
| `.get_raw()` | `dict` | Slovník surových 16bitových hodnot `{"temp_raw": int, "humidity_raw": int}`. |

---

### 2. Akcelerometr a gyroskop `MPU6050` (`self.hal.mpu`)
*Pozor: Pokud senzor není připojen na I2C, `self.hal.mpu` je `None`. Výchozí rozsahy jsou $\pm 2\text{ g}$ a $\pm 250^\circ/\text{s}$.*

| Metoda | Návratová hodnota | Popis |
| :--- | :--- | :--- |
| `.get_accel()` | `tuple[float, float, float]` | Zrychlení `(ax, ay, az)` v jednotkách $g$ ($1\text{ g} \approx 9.81\text{ m/s}^2$). |
| `.get_gyro()` | `tuple[float, float, float]` | Úhlová rychlost `(gx, gy, gz)` ve stupních za sekundu ($^\circ/\text{s}$). |
| `.get_temp()` | `float` | Vnitřní teplota čipu MPU-6050 ve $^\circ\text{C}$. |
| `.calibrate_gyro(samples=100)` | `None` | Zkalibruje klidový drift gyroskopu (zařízení musí být v klidu; trvá cca `200 ms`). |
| `.get_all()` | `dict` | Slovník `{"accel_g": (ax, ay, az), "gyro_dps": (gx, gy, gz), "temp_c": float}`. |

---

### 3. Magnetometr `QMC5883P` (`self.hal.mag`)
*Pozor: Pokud senzor není připojen na I2C, `self.hal.mag` je `None`.*

| Metoda | Návratová hodnota | Popis |
| :--- | :--- | :--- |
| `.get_mag()` | `tuple[float, float, float]` | Intenzita magnetického pole `(mx, my, mz)` v mikrotesla ($\mu\text{T}$). |
| `.get_raw()` | `tuple[int, int, int]` | Surové hodnoty z ADC převodníku `(mx, my, mz)`. |
| `.get_all()` | `dict` | Slovník `{"mag_ut": (mx, my, mz)}`. |

---

### 4. GPS přijímač `GPS_NEO6M` (`self.hal.gps`)
*Objekt `self.hal.gps` existuje vždy (komunikuje přes UART).*

| Metoda | Návratová hodnota | Popis |
| :--- | :--- | :--- |
| `.has_fix()` | `bool` | `True`, pokud má GPS modul platnou polohu (fix). |
| `.get_position()` | `tuple[float \| None, float \| None, float \| None]` | N-tice `(lat, lon, alt_m)` – zeměpisná šířka (stupně), délka (stupně) a nadmořská výška (metry). |
| `.get_speed()` | `float \| None` | Rychlost pohybu v $\text{km/h}$. |
| `.get_time()` | `tuple[str \| None, str \| None]` | N-tice `(utc_date, utc_time)` ve formátu NMEA (např. `("091226", "142530.00")`). |
| `.get_raw_sentence()` | `str` | Poslední přijatá platná NMEA věta (GGA nebo RMC). |
| `.get_all()` | `dict` | Slovník všech hodnot: `has_fix`, `lat`, `lon`, `alt_m`, `speed_kmh`, `course_deg`, `satellites`, `utc_time`, `utc_date`. |