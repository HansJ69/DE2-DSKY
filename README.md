# DE2-DSKY

**8. Apollo DSKY console maquette**: maketa ovládacího rozhraní DSKY z kosmické lodi Apollo.

## O DSKY

**DSKY** (Display and Keyboard) bylo uživatelské rozhraní palubního počítače **Apollo Guidance Computer (AGC)**, vyvinutého v MIT Instrumentation Laboratory. Prostřednictvím DSKY komunikovali astronauti s počítačem během letů na Měsíc.
![Originální DSKY z programu Apollo](pictures/dsky_interface.png)
*Originální DSKY z programu Apollo*
### Co DSKY umožňovalo

- zadávat příkazy a data do počítače,
- kontrolovat stav lodi,
- počítat korekce dráhy,
- řídit motory,
- provádět astronomickou navigaci.

### Systém VERB a NOUN

Místo textového nebo grafického rozhraní se používal jednoduchý dvojslovný systém:

- **VERB** (sloveso) určuje, *jakou akci* provést,
- **NOUN** (podstatné jméno) určuje, *čeho se akce týká*.

Příklad: `VERB 16 NOUN 36` znamená "průběžně zobrazuj čas počítače".

### Displej a kontrolky

Údaje se zobrazovaly na elektroluminiscenčním displeji, který ukazoval číselné hodnoty ve třech řádcích (registry R1, R2, R3) a kódy programu, VERB a NOUN. Součástí panelu byla také sada stavových kontrolek, například:

![Popis prvků rozhraní DSKY](pictures/dsky_interface_diagram.png)
*Popis prvků originálního DSKY*

- `COMP ACTY` (počítač právě pracuje),
- `PROG` (chyba programu),
- `OPR ERR` (chyba obsluhy),
- `GIMBAL LOCK` (blokace kardanového závěsu).

## O projektu

Cílem projektu je co nejvěrněji napodobit rozhraní **DSKY** z Apolla. Maketa je postavená na **Raspberry Pi Pico** a **vlastní desce plošných spojů (PCB)**.

### Funkce

- Zadávání příkazů systémem **VERB / NOUN** stejně jako v Apolu.
- Několik původních kombinací VERB a NOUN, například zobrazení času.
- Čtení dat z **GPS** a **IMU** přes vlastní VERB/NOUN kódy.
- Vlastní příkazy nad rámec originálu.

### Autentičnost

- **Klávesnice:** mechanické spínače pro odpovídající hmat a zvuk tlačítek.
- **Displej:** místo hotových displejů jsou segmenty tvořeny jednotlivými LED diodami, nad kterými je tvarovaný difuzér. Ten světlo rozptýlí a vytvoří tvar sedmisegmentové číslice. Barva a vzhled se tak co nejvíc blíží původnímu elektroluminiscenčnímu displeji.
- **Kontrolky:** stavové indikátory (původně žárovičky v oknech kontrolek) jsou na panelu ve stejném uspořádání jako na originále.

### Multiplexování

Aby se ušetřily piny Pica, je většina periferií řízena **multiplexně**:

- **Klávesnice** je zapojena jako maticová (řádky a sloupce).
- **LED segmenty displeje** jsou ovládány multiplexem, kdy se jednotlivé číslice rychle střídají.
- **Kontrolky** jsou ve vlastní multiplexní matici.

## Schéma

### Blokové schéma obvodu

![Blokové schéma obvodu](pictures/blokove_schema_svetle.png)



## Hardware

### Kusovník (BOM)

| Kategorie | Hodnota / Typ | Pouzdro / Footprint | DSKY | LK | MB | Celkem | Reference & Poznámky | Odkaz / Datasheet |
|---|---|---|---:|---:|---:|---:|---|---|
| LED (SMD) | LED 0805 Studená bílá (Cold White) | 0805 (2012 Metric) | 188 | 0 | 0 | 188 | DSKY: D3–D190 | – |
| LED (SMD) | LED 0805 Teplá bílá (Warm White) | 0805 (2012 Metric) | 0 | 14 | 0 | 14 | LK: D1–D14 (výstražné kontrolky) | – |
| LED (THT) | LED 3mm / 5mm Studená bílá (Cold White) | THT (pro spínače Cherry MX) | 0 | 19 | 0 | 19 | LK: podsvícení SW1–SW19 | – |
| Spínač | Cherry MX (1.00u s otvorem pro LED) | CherryMX_1.00u_LED | 0 | 19 | 0 | 19 | LK: SW1–SW19 | [Alza – Keychron K Pro Switch Mint](https://www.alza.cz/keychron-k-pro-switch-mint-110-pcs-d12749940.htm) |
| IO (Driver) | SCT2024CSSG | SSOP-24 | 12 | 3 | 0 | 15 | DSKY: IC1–IC12; LK: IC1–IC3 | [SCT2024 Datasheet (AllDatasheet)](https://www.alldatasheet.com/view.jsp?Searchword=SCT2024) |
| Mikrokontrolér | Raspberry Pi Pico W | THT Modul | 0 | 0 | 1 | 1 | MB: A1 | [Raspberry Pi Pico Datasheet (PDF)](https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf) |
| Napájení | DC/DC měnič LM2596 modul | DC_DC_LM2596_small | 0 | 1 | 0 | 1 | LK: U1 | [Drátek – Modul LM2596](https://dratek.cz/arduino-platforma/1303-stepdown-nastavitelny-menic-s-lm2596-dc-dc.html) / [TI LM2596 Datasheet (PDF)](https://www.ti.com/lit/ds/symlink/lm2596.pdf) |
| Napájení | LD1117V33 (3.3V LDO) | TO-220-3 Vertical | 0 | 1 | 1 | 2 | LK: U2; MB: U1 | – |
| Napájení | LM7805 (5V regulátor) | TO-220-3 Vertical | 0 | 0 | 1 | 1 | MB: U2 | – |
| Dioda | SS24A (Schottky 40V 2A) | SMA (DO-214AC) | 0 | 0 | 1 | 1 | MB: D1 | – |
| Kondenzátor | 4.7 µF (4u7) | 0805 (2012 Metric) | 12 | 3 | 0 | 15 | DSKY: C1–C12; LK: C1–C3 | – |
| Rezistor | 33 Ω | 0805 (2012 Metric) | 0 | 0 | 5 | 5 | MB: R1–R5 | – |
| Rezistor | 750 Ω | 0805 (2012 Metric) | 0 | 1 | 0 | 1 | LK: R1 | – |
| Rezistor | 910 Ω | 0805 (2012 Metric) | 12 | 2 | 0 | 14 | DSKY: R1–R12; LK: R2, R3 | – |
| Konektor | JST XH 1x04 pin (2.50 mm) | JST_XH_B4B-XH-A | 0 | 0 | 2 | 2 | MB: J7, J8 | – |
| Konektor | JST XH 1x08 pin (2.50 mm) | JST_XH_B8B-XH-A | 0 | 1 | 1 | 2 | LK: J1; MB: J4 | – |
| Konektor | JST XH 1x10 pin (2.50 mm) | JST_XH_B10B-XH-A | 1 | 0 | 1 | 2 | DSKY: J1; MB: J6 | – |
| Konektor | JST XH 1x11 pin (2.50 mm) | JST_XH_B11B-XH-A | 0 | 1 | 1 | 2 | LK: J2; MB: J5 | – |
| Svorkovnice | Phoenix Contact MCV 1,5/2-G-5.08 (1x02) | PhoenixContact 5.08 mm | 0 | 0 | 3 | 3 | MB: J1, J2, J3 | – |
| Pin Header | PinHeader 1x07 pin (2.54 mm) | PinHeader_1x07_P2.54mm | 0 | 0 | 3 | 3 | MB: J9, J10, J11 | – |
| **CELKEM SOUČÁSTEK** | | | **225** | **65** | **20** | **310** | | |

## Software

- Jazyk / platforma: MicroPython na Raspberry Pi Pico 2 W
- Knihovny: pouze vestavěné moduly MicroPythonu, žádné externí závislosti
  - `machine` – `Pin`, `SPI`, `PWM`, `I2C`, `UART` (periferie Pica)
  - `network`, `socket`, `select` – Wi-Fi a webové rozhraní
  - `time`, `math`, `struct`, `json`, `os` – časování, výpočty, zpracování dat ze senzorů a konfigurace
- Ovladače senzorů (HTU21D, MPU6050, QMC5883P, GPS NEO-6M) jsou napsané přímo v projektu, bez knihoven třetích stran.

### Architektura

Firmware je rozdělen do vrstev. Zatím je hotová vrstva HAL, další dvě jsou navržené ve specifikaci (`apollo_dsky_operation_firmware_specification.md`).

| Vrstva | Soubor | Úloha |
|---|---|---|
| Konfigurace | `hw_config.py` | Všechny piny, konstanty, bitové mapy posuvných registrů, font sedmisegmentovky a mapa klávesnice. Hardware se mění jen zde. |
| Prvky displeje | `dsky_elements.py` | Třídy `Segment`, `Digit`, `ControlRegister` (PROG, VERB, NOUN) a `DataRegister` (R1–R3 se znaménkem). Obsahují neblokující blikání a časovače. |
| Klávesnice | `dsky_keypad.py` | `KeypadMatrix` skenuje matici 4×5, filtruje zákmity (25 ms) a ukládá události `KEY_DOWN` / `KEY_UP` do FIFO fronty. |
| Fasáda HAL | `dsky_hal.py` | Třída `DSKY_HAL` spojuje vše dohromady, řídí SPI a PWM a obsahuje lamp test. |
| Ukázka | `example_hal.py` | Demo použití HAL a neblokující hlavní smyčky. |
| UI stavový automat, dispatcher, programy | – | Zatím neimplementováno, viz specifikace. |

### Princip činnosti HAL

- **Displej a kontrolky:** 240bitový framebuffer (30 B) se po SPI0 posílá do řetězu posuvných registrů (LED driverů SCT2024) a potvrzuje se pulzem na pinu LATCH. Data se odesílají jen při změně (`_dirty` příznak).
- **Jas:** tři nezávislé PWM kanály na pinech OE (`DISPLAY`, `ALARM`, `KEYBOARD`), jas 0–100 %.
- **Neblokující běh:** hlavní smyčka volá `hal.update()`, který skenuje klávesnici, obsluhuje blikání a časovače a případně odešle buffer.
- **Rozhraní:** `hal.r1.set_value(-361)`, `hal.alarms["OPR ERR"].blink()`, `hal.key_leds[key].on()`, `hal.get_key_events()`, `hal.lamp_test()`.

### Piny

![Popis zapojení GPIO](pictures/raspberryPi_GPIO_assignment.png)
*Popis prvků originálního DSKY*

| Funkce | Piny |
|---|---|
| SPI0 (SCK / MOSI) | GP2 / GP3 |
| Latch | GP9 |
| OE (displej / alarmy / klávesnice) | GP8 / GP7 / GP6 |
| Řádky klávesnice | GP13, GP12, GP11, GP10 |
| Sloupce klávesnice | GP14, GP15, GP16, GP18, GP17 |
| I2C (SDA / SCL), rezerva pro čidla | GP4 / GP5 |
| UART (TX / RX), rezerva | GP0 / GP1 |

### Plánovaná část (dle specifikace)

- Stavový automat UI: `IDLE`, `ENTER_VERB`, `ENTER_NOUN`, `ENTER_DATA_R1–R3`, `LAMP_TEST`, `ERROR`
- Dispatcher příkazů `(verb, noun)` a registr verbů, nounů a programů
- Standardní verby: V06, V16, V21, V22, V23, V25, V35, V37
- Příklady programů: P00 (nečinnost), P10 (teploměr), P20 (kalkulačka)

### Nahrání a spuštění

- VScode

## Fotky / ukázka

<table>
  <tr>
    <td><img src="pictures/IMG_1879.jpg" alt="Oživování DSKY – všechny desky zapojené na stole"></td>
    <td><img src="pictures/IMG_1880.jpg" alt="Oživování DSKY – rozsvícené kontrolky a LED displej"></td>
  </tr>
</table>

*Oživování elektroniky: hlavní deska s Raspberry Pi Pico (vlevo), deska výstražných kontrolek, LED displej a klávesnice se spínači.*
## Zdroje a inspirace

- https://github.com/rrainey/DSKY-digital-indicator-replica/tree/master
- https://github.com/Apollo-Replica/DSKY/tree/main
- https://github.com/ManoDaSilva/AGC_DSKY_Replica

## Tým

|Jméno|GitHub|Role|
|-------|--------|------|
| Adam Šimůnek | [@adamsim10](https://github.com/adamsim10) | software |
| Jan Pikner | [@HansJ69](https://github.com/HansJ69) | hardware |
| Jan Mareš | [@Error-30](https://github.com/Error-30) | dokumentace |

## Struktura repozitáře

```
DE2-DSKY/
├── docs/                         # prostor pro dokumentaci
├── models/                       # 3D modely krabičky pro tisk
│   ├── Aprint.3mf
│   ├── Bprint.3mf
│   └── Cprint.3mf
├── pictures/                     # obrázky a schémata použité v README
│   ├── blokove_schema_svetle.png
│   ├── dsky_interface.png
│   ├── dsky_interface_diagram.png
│   ├── raspberryPi_GPIO_assignment.png
│   ├── IMG_1879.jpg
│   └── IMG_1880.jpg
├── pcb/                          # návrhy desek v KiCadu
│   ├── led_display/              # deska LED displeje
│   │   ├── DSKY_led_display.kicad_pro
│   │   ├── DSKY_led_display.kicad_sch
│   │   ├── DSKY_led_display.kicad_pcb
│   │   └── gerber-V7/            # výrobní data (Gerbery a vrtání)
│   ├── lights_keyboard/          # deska kontrolek a klávesnice
│   │   ├── lights_keyboard.kicad_pro
│   │   ├── lights_keyboard.kicad_sch
│   │   ├── lights_keyboard.kicad_pcb
│   │   ├── buttonmatrix.kicad_sch
│   │   ├── external_connections.kicad_sch
│   │   ├── lights.kicad_sch
│   │   └── Gerber Files/         # výrobní data (Gerbery a vrtání)
│   └── main_board/               # hlavní deska
│       ├── main_board.kicad_pro
│       ├── main_board.kicad_sch
│       ├── main_board.kicad_pcb
│       └── gerber/               # výrobní data (Gerbery a vrtání)
├── src/                          # firmware v MicroPythonu
│   ├── main.py                   # vstupní bod, spouští systém
│   ├── hw_config.py              # piny, bitové mapy, font, mapa klávesnice
│   ├── sys_config.py             # konfigurace systému, verby a nouny
│   ├── web_config.py             # nastavení Wi-Fi a webového serveru
│   ├── dsky_hal.py               # hardwarová vrstva (SPI, PWM, lamp test)
│   ├── dsky_elements.py          # prvky displeje (segmenty, registry)
│   ├── dsky_keypad.py            # skenování maticové klávesnice
│   ├── dsky_system.py            # stavový automat, VERB/NOUN, senzory
│   ├── dsky_web.py               # webové rozhraní
│   ├── index.html                # stránka webového rozhraní
│   ├── example_hal.py            # ukázka použití HAL
│   ├── LED_TEST.py               # test LED
│   ├── programs/                 # programy (P00 nečinnost, P02 kalkulačka, P99)
│   └── dokumentace/              # dokumentace firmwaru (API, verby a nouny, tvorba programů)
├── DE2_DSKY_poster.pdf           # poster projektu
├── LICENSE
└── README.md
```

V podsložkách s PCB jsou také pomocné soubory KiCadu, knihovny a zálohy návrhů. Výrobní data desky klávesnice jsou uložena také jako archiv `Gerber Files.zip`.

## Stav projektu

- [x] Návrh schématu (PCB)
- [x] Výběr součástek
- [x] Návrh PCB
- [ ] BOM
- [x] Schema zapojení (přibližné)
- [ ] Blokové schéma
- [ ] Dokumentace a fotky

## Licence

Projekt je šířen pod licencí GPL-3.0, viz soubor [LICENSE](LICENSE).
