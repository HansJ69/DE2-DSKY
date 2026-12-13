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

Cílem projektu je co nejvěrněji napodobit rozhraní **DSKY** z Apolla. Maketa je postavená na **Raspberry Pi Pico 2 W** a **třech vlastních deskách plošných spojů (PCB)**.

### Funkce

- Zadávání příkazů systémem **VERB / NOUN** stejně jako v Apollu.
- Původní verby, např. **V06** (zobrazení), **V16** (průběžné sledování), **V21–V25** (zadání dat), **V34** (ukončení), **V35** (lamp test), **V37** (změna programu).
- Čtení dat ze senzorů přes vlastní nouny: teplota a vlhkost (**N70**), akcelerometr a gyroskop (**N80–N82**), kompas (**N90–N91**), GPS poloha, čas a datum (**N60–N65**).
- Programy: **P00** (nečinnost), **P02** (kalkulačka), **P99** (světelná show).
- Webové rozhraní přes Wi-Fi Pica.

### Autentičnost

- **Klávesnice:** mechanické spínače Cherry MX pro odpovídající hmat a zvuk tlačítek.
- **Displej:** místo hotových displejů jsou segmenty tvořeny jednotlivými LED diodami, nad kterými je tvarovaný difuzér. Ten světlo rozptýlí a vytvoří tvar sedmisegmentové číslice. Barva a vzhled se tak co nejvíc blíží původnímu elektroluminiscenčnímu displeji.
- **Kontrolky:** stavové indikátory (původně žárovičky v oknech kontrolek) jsou na panelu ve stejném uspořádání jako na originále.

### Řízení LED a klávesnice

Aby se ušetřily piny Pica:

- **Všechny LED** (segmenty displeje, výstražné kontrolky i podsvícení kláves) jsou řízeny **staticky** přes jeden řetěz 15 posuvných registrů s proudovými výstupy **SCT2024** (15 × 16 = 240 výstupů). Každá LED má vlastní výstup, displej se tedy nemultiplexuje a nebliká. Celý řetěz se ovládá jen třemi signály (DATA, CLK, LATCH) a jas třemi PWM signály (OE).
  - bity 0–191: deska displeje (12 × SCT2024),
  - bity 192–239: deska kontrolek a klávesnice (3 × SCT2024).
- **Klávesnice** je zapojena jako **maticová** 4 řádky × 5 sloupců a skenuje se multiplexně.

## Schémata

### Blokové schéma

![Blokové schéma obvodu](pictures/blokove_schema_svetle.png)

### Schéma zapojení

Elektrická schémata jednotlivých desek (export z KiCadu 10):

| Deska | Schéma (PDF) | Projekt KiCad |
|---|---|---|
| Hlavní deska (Pico, napájení, konektory) | [main_board.pdf](pcb/main_board/main_board.pdf) | [`pcb/main_board/`](pcb/main_board/) |
| Deska LED displeje | [DSKY_led_display.pdf](pcb/led_display/DSKY_led_display.pdf) | [`pcb/led_display/`](pcb/led_display/) |
| Deska kontrolek a klávesnice (4 listy: hlavní, matice tlačítek, kontrolky, konektory) | [lights_keyboard.pdf](pcb/lights_keyboard/lights_keyboard.pdf) | [`pcb/lights_keyboard/`](pcb/lights_keyboard/) |

### Přiřazení pinů

![Přiřazení GPIO pinů Raspberry Pi Pico](pictures/raspberryPi_GPIO_assignment.png)
*Přiřazení GPIO pinů Raspberry Pi Pico (platné hodnoty viz tabulka)*

| Funkce | Piny |
|---|---|
| UART – GPS (TX / RX) | GP0 / GP1 |
| SPI0 – posuvné registry (CLK / DATA) | GP2 / GP3 |
| I2C – senzory (SDA / SCL) | GP4 / GP5 |
| OE – PWM jas (klávesnice / kontrolky / displej) | GP6 / GP7 / GP8 |
| LATCH | GP9 |
| Řádky klávesnice Y0, Y1, Y2, Y3 | GP13, GP12, GP11, GP10 |
| Sloupce klávesnice X0, X1, X2, X3, X4 | GP15, GP14, GP16, GP18, GP17 |

## Hardware

### Napájení

Celé zařízení se napájí z externího zdroje **12 V** přes svorkovnici na hlavní desce.

- **12 V** → ochranná dioda SS24A (proti přepólování) → rozvod +12V
- **LM7805** → **5 V** 
- **LD1117V33** → **3,3 V** pro senzory na I2C a GPS
- **LM2596** (step-down) → napájení LED (nastavitelné podle potřeby základního jasu)
- Deska kontrolek a klávesnice má vlastní LD1117V33, aby posuvné registry SCT2024 měly oddělené napájení.

Proud LED nastavují rezistory R-EXT u SCT2024 (750 Ω / 910 Ω).

### Kusovník (BOM)

**DSKY** = deska displeje, **LK** = deska kontrolek a klávesnice, **MB** = hlavní deska.

| Součástka | Funkce | Pouzdro | DSKY | LK | MB | Celkem | Reference | Datasheet / odkaz |
|---|---|---|---:|---:|---:|---:|---|---|
| Raspberry Pi Pico 2 W | řídicí mikrokontrolér (RP2350, Wi-Fi) | THT modul | 0 | 0 | 1 | 1 | MB: A1 | [Pico 2 W datasheet](https://datasheets.raspberrypi.com/picow/pico-2-w-datasheet.pdf) |
| SCT2024CSSG | 16kanálový posuvný registr s proudovými výstupy, budí LED | SSOP-24 | 12 | 3 | 0 | 15 | DSKY: IC1–IC12; LK: IC1–IC3 | [SCT2024](https://www.alldatasheet.com/view.jsp?Searchword=SCT2024) |
| LED 0805 studená bílá | segmenty displeje (PROG, VERB, NOUN, R1–R3) | 0805 | 188 | 0 | 0 | 188 | DSKY: D3–D190 | – |
| LED 0805 teplá bílá | výstražné kontrolky | 0805 | 0 | 14 | 0 | 14 | LK: D1–D14 | – |
| LED 3 mm studená bílá | podsvícení kláves | THT | 0 | 19 | 0 | 19 | LK: podsvícení SW1–SW19 | – |
| Spínač Cherry MX (1u, s otvorem pro LED) | tlačítka klávesnice | CherryMX_1.00u_LED | 0 | 19 | 0 | 19 | LK: SW1–SW19 | [Alza – Keychron K Pro Switch Mint](https://www.alza.cz/keychron-k-pro-switch-mint-110-pcs-d12749940.htm) |
| Modul LM2596 | step-down měnič, napájení LED | DC_DC_LM2596_small | 0 | 1 | 0 | 1 | LK: U1 | [TI LM2596](https://www.ti.com/lit/ds/symlink/lm2596.pdf) / [Drátek](https://dratek.cz/arduino-platforma/1303-stepdown-nastavitelny-menic-s-lm2596-dc-dc.html) |
| LM7805 | lineární stabilizátor 5 V | TO-220 | 0 | 0 | 1 | 1 | MB: U2 | [TI LM340 / LM7805](https://www.ti.com/lit/ds/symlink/lm340.pdf) |
| LD1117V33 | LDO stabilizátor 3,3 V | TO-220 | 0 | 1 | 1 | 2 | LK: U2; MB: U1 | [ST LD1117](https://www.st.com/resource/en/datasheet/ld1117.pdf) |
| SS24A (Schottky 40 V / 2 A) | ochrana proti přepólování napájení | SMA (DO-214AC) | 0 | 0 | 1 | 1 | MB: D1 | [SS24A](https://www.farnell.com/datasheets/2864056.pdf) |
| Kondenzátor 4,7 µF | blokování napájení SCT2024 | 0805 | 12 | 3 | 0 | 15 | DSKY: C1–C12; LK: C1–C3 | – |
| Rezistor 33 Ω | sériové rezistory na signálech k deskám | 0805 | 0 | 0 | 5 | 5 | MB: R1–R5 | – |
| Rezistor 750 Ω | nastavení proudu LED (R-EXT SCT2024) | 0805 | 0 | 1 | 0 | 1 | LK: R1 | – |
| Rezistor 910 Ω | nastavení proudu LED (R-EXT SCT2024) | 0805 | 12 | 2 | 0 | 14 | DSKY: R1–R12; LK: R2, R3 | – |
| JST XH 1×4 | konektory I2C a UART pro senzory a GPS | JST_XH_B4B-XH-A | 0 | 0 | 2 | 2 | MB: J7, J8 | [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) |
| JST XH 1×8 | propojení s deskou kontrolek – řízení LED (DATA, CLK, LATCH, OE) | JST_XH_B8B-XH-A | 0 | 1 | 1 | 2 | LK: J1; MB: J4 | [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) |
| JST XH 1×10 | propojení s deskou displeje | JST_XH_B10B-XH-A | 1 | 0 | 1 | 2 | DSKY: J1; MB: J6 | [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) |
| JST XH 1×11 | propojení s deskou klávesnice – matice tlačítek | JST_XH_B11B-XH-A | 0 | 1 | 1 | 2 | LK: J2; MB: J5 | [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) |
| Svorkovnice Phoenix MCV 1,5/2-G-5.08 | vstup napájení, napájení LED, měnič | 5,08 mm | 0 | 0 | 3 | 3 | MB: J1, J2, J3 | – |
| Pin header 1×7 | rozvod +3,3 V, GND a vývody GPIO pro senzory | 2,54 mm | 0 | 0 | 3 | 3 | MB: J9, J10, J11 | – |
| **Celkem na deskách** | | | **225** | **65** | **20** | **310** | | |

**Externí moduly** (připojené kabelem k hlavní desce):

| Modul | Funkce | Rozhraní | Počet | Datasheet |
|---|---|---|---:|---|
| GY-213V-HTU21D | teplota a vlhkost | I2C (0x40) | 1 | [HTU21D](https://cdn.sparkfun.com/assets/4/d/6/3/8/ENG_DS_HPC199_6_A6.pdf) |
| MPU-6050 | akcelerometr a gyroskop | I2C (0x68) | 1 | [MPU-6000/6050](https://invensense.tdk.com/wp-content/uploads/2015/02/MPU-6000-Datasheet1.pdf) |
| QMC5883P | kompas (magnetometr) | I2C (0x2C) | 1 | [QMC5883P](https://cdn-shop.adafruit.com/product-files/6388/C2847467.pdf) |
| GY-NEO6MV2 (u-blox NEO-6M) | GPS – poloha, čas, datum | UART 9600 Bd | 1 | [u-blox NEO-6](https://content.u-blox.com/sites/default/files/products/documents/NEO-6_DataSheet_%28GPS.G6-HW-09005%29.pdf) |

## Software

- Jazyk / platforma: **MicroPython `v1.28.0`** (port `RPI_PICO2_W`) na Raspberry Pi Pico 2 W
- Knihovny: pouze vestavěné moduly MicroPythonu, žádné externí závislosti
  - `machine` – `Pin`, `SPI`, `PWM`, `I2C`, `UART` (periferie Pica)
  - `network`, `socket`, `select` – Wi-Fi a webové rozhraní
  - `time`, `math`, `struct`, `json`, `os` – časování, výpočty, zpracování dat ze senzorů a konfigurace
- Ovladače senzorů (HTU21D, MPU6050, QMC5883P, GPS NEO-6M) jsou napsané přímo v projektu, bez knihoven třetích stran.

### Architektura

Firmware je rozdělen do tří vrstev: hardwarová vrstva (HAL), systémová vrstva (VERB/NOUN, stavový automat) a programy. Podrobná dokumentace je ve složce [`src/dokumentace/`](src/dokumentace/).

| Vrstva | Soubor | Úloha |
|---|---|---|
| Vstupní bod | [`main.py`](src/main.py) | Vytvoří HAL, systém a webový server a v nekonečné smyčce je obsluhuje. |
| Konfigurace HW | [`hw_config.py`](src/hw_config.py) | Všechny piny, konstanty, bitové mapy posuvných registrů, font sedmisegmentovky a mapa klávesnice. Hardware se mění jen zde. |
| Konfigurace systému | [`sys_config.py`](src/sys_config.py) | Čísla verbů, nounů a programů, časování systémové vrstvy. |
| Prvky displeje | [`dsky_elements.py`](src/dsky_elements.py) | Třídy `Segment`, `Digit`, `ControlRegister` (PROG, VERB, NOUN) a `DataRegister` (R1–R3 se znaménkem). Neblokující blikání a časovače. |
| Klávesnice | [`dsky_keypad.py`](src/dsky_keypad.py) | `KeypadMatrix` skenuje matici 4×5, filtruje zákmity a ukládá události `KEY_DOWN` / `KEY_UP` do FIFO fronty. |
| HAL | [`dsky_hal.py`](src/dsky_hal.py) | Třída `DSKY_HAL` řídí SPI, PWM, klávesnici, senzory a GPS, obsahuje lamp test. |
| Systémová vrstva | [`dsky_system.py`](src/dsky_system.py) | Stavový automat zadávání VERB/NOUN, dispatcher příkazů, globální nouny senzorů, přepínání programů. |
| Programy | [`programs/`](src/programs/) | [`P00`](src/programs/p00_idle.py) nečinnost, [`P02`](src/programs/p02_calc.py) kalkulačka, [`P99`](src/programs/p99_fun.py) světelná show. Společný základ [`base_program.py`](src/programs/base_program.py). |
| Web | [`dsky_web.py`](src/dsky_web.py), [`index.html`](src/index.html), [`web_config.py`](src/web_config.py) | Neblokující HTTP server a webové rozhraní přes Wi-Fi. |

### Návrh softwaru

Hlavní smyčka firmwaru ([`main.py`](src/main.py), [`dsky_system.py`](src/dsky_system.py)). Všechny úlohy běží kooperativně a neblokujícím způsobem:

```mermaid
flowchart TD
    A(["Start: main.py"]) --> B["Vytvoření objektů<br/>DSKY_HAL, DSKYSystem, DSKYWebServer"]
    B --> C{{"Nekonečná smyčka"}}
    C --> D["system.update()"]
    D --> D1["hal.update()<br/>skenování klávesnice, čtení senzorů a GPS,<br/>blikání prvků, odeslání framebufferu po SPI (jen při změně)"]
    D1 --> E{"Běží lamp test V35?"}
    E -- ano --> E1{"Uplynulo 5 s<br/>nebo stisk RSET?"}
    E1 -- ano --> E2["Konec lamp testu,<br/>obnova původního displeje"] --> W
    E1 -- ne --> W
    E -- ne --> F["Zpracování událostí KEY_DOWN<br/>stavovým automatem VERB/NOUN"]
    F --> G{"Aktivní monitor V11–V17<br/>a uplynulo 500 ms?"}
    G -- ano --> G1["Obnova hodnot v R1–R3"] --> H
    G -- ne --> H["Běh aktivního programu<br/>program.update()"]
    H --> W["web.update()<br/>neblokující obsluha HTTP klientů"]
    W --> S["Pauza 1 ms"] --> C
```

Stavový automat zadávání příkazů VERB / NOUN ([`dsky_system.py`](src/dsky_system.py)):

```mermaid
flowchart TD
    I(["IDLE<br/>čekání na klávesu"]) -- VERB --> EV["ENTER_VERB<br/>zadávání 2 číslic verbu"]
    I -- NOUN --> EN["ENTER_NOUN<br/>zadávání 2 číslic nounu"]
    EV -- NOUN --> EN
    EV -- ENTR --> X{"Vykonání příkazu"}
    EN -- ENTR --> X
    X -- "V21–V25" --> ED["ENTER_DATA<br/>zadávání dat do R1–R3<br/>(ENTR po každém registru)"]
    X -- "V37 bez nounu" --> EP["ENTER_PROG<br/>zadávání čísla programu"]
    X -- "V35" --> LT["LAMP_TEST<br/>všechny LED na 5 s"]
    X -- "ostatní platné" --> R(["zpět do IDLE"])
    X -- "neplatný příkaz" --> ER["ERROR<br/>bliká OPR ERR"]
    ED -- "hotovo" --> R
    EP -- "číslo + ENTR" --> R
    LT -- "po 5 s / RSET" --> R
    ER -- RSET --> R
    R -.-> I
```

Do stavu ERROR vede chybná klávesa nebo špatný počet číslic z kteréhokoli stavu; v ERROR se ignorují všechny klávesy kromě RSET. Klávesa KEY REL vrací ze stavů zadávání do IDLE, RSET vrací do IDLE vždy.

Vykonání příkazu po stisku ENTR (dispatcher verbů):

```mermaid
flowchart LR
    A["ENTR:<br/>vykonání příkazu"] --> V{"Číslo verbu"}
    V -- "V01–V07" --> V0["Jednorázové zobrazení nounu<br/>v R1–R3 (OCT / DEC / DP)"]
    V -- "V11–V17" --> V1["Monitor: obnova nounu<br/>každých 500 ms"]
    V -- "V27" --> V27["Číslo programu, počet<br/>programů a verze ROM"]
    V -- "V32 / V33" --> V3["Recycle / Proceed<br/>předáno programu"]
    V -- "V34" --> V34["Terminate: konec monitoru,<br/>smazání registrů"]
    V -- "V35" --> V35["Lamp test na 5 s"]
    V -- "V36" --> V36["Fresh start: návrat do P00"]
    V -- "V21–V25" --> V2{"Lze do nounu<br/>zapisovat?"}
    V2 -- ano --> V2a["Zadávání dat do R1–R3"]
    V2 -- ne --> E1["OPR ERR"]
    V -- "V37" --> V37{"Je zadán noun?"}
    V37 -- ano --> V37a["Přepnutí na program Pxx"]
    V37 -- ne --> V37b["Čekání na číslo programu"]
    V -- "jiný" --> P{"Obslouží ho<br/>aktivní program?<br/>(např. V40–V42 v P02)"}
    P -- ano --> OK["Vlastní akce programu"]
    P -- ne --> E2["OPR ERR"]
```

### Princip činnosti

- **Displej a kontrolky:** 240bitový framebuffer (30 B) se po SPI0 posílá do řetězu posuvných registrů SCT2024 a potvrzuje se pulzem na pinu LATCH. Data se odesílají jen při změně (příznak `_dirty`).
- **Jas:** tři nezávislé PWM kanály na pinech OE (`DISPLAY`, `ALARM`, `KEYBOARD`), jas 0–100 %.
- **Neblokující běh:** všechny úlohy běží kooperativně v jedné smyčce. Žádná nečeká aktivně, každá si podle `time.ticks_ms()` hlídá, kdy má znovu proběhnout.

### Časování úloh

Hlavní smyčka (`main.py`) v každém průchodu zavolá `system.update()` (ten volá `hal.update()`) a `web.update()` a pak čeká 1 ms. Jednotlivé úlohy mají tyto periody:

| Úloha | Perioda / čas | Konstanta |
|---|---|---|
| Hlavní smyčka | každý průchod + pauza 1 ms | `MAIN_LOOP_SLEEP_MS` |
| Skenování klávesnice | každý průchod | – |
| Potlačení zákmitů klávesy | 25 ms | `KEYPAD_DEBOUNCE_MS` |
| Ustálení řádku při skenování | 5 µs | `KEYPAD_SETTLE_US` |
| Odeslání dat do posuvných registrů | jen při změně, SPI 1 MHz (240 bitů ≈ 0,25 ms) | `SPI_BAUDRATE` |
| PWM jasu (OE) | 1 kHz | `PWM_FREQ_HZ` |
| Čtení HTU21D (teplota, vlhkost) | 1000 ms, převod 55 ms | `HTU21D_POLL_PERIOD_MS`, `HTU21D_MEAS_TIME_MS` |
| Čtení MPU-6050 (akcelerometr, gyro) | 20 ms (50 Hz) | `MPU6050_POLL_PERIOD_MS` |
| Čtení QMC5883P (kompas) | 50 ms (20 Hz) | `QMC5883P_POLL_PERIOD_MS` |
| Sběrnice I2C | 400 kHz | `I2C_FREQ` |
| Příjem NMEA z GPS | každý průchod, UART 9600 Bd | `GPS_BAUDRATE` |
| Obnova monitorovaných hodnot (V11–V17) | 500 ms | `MONITOR_PERIOD_MS` |
| Bliknutí COMP ACTY | 120 ms | `COMP_ACTY_PULSE_MS` |
| Blikání VERB + NOUN při zadávání | 500 ms (2 Hz) | `VN_FLASH_PERIOD_MS` |
| Blikání OPR ERR | 300 ms | `ERR_FLASH_PERIOD_MS` |
| Blikání KEY REL | 400 ms | `KEY_REL_FLASH_PERIOD_MS` |
| Lamp test (V35) | 5 s | `LAMP_TEST_DURATION_MS` |
| Obsluha webových klientů | každý průchod (neblokující `select`), odpojení po 15 s nečinnosti | `_CLIENT_IDLE_TIMEOUT_MS` |
| Připojení k Wi-Fi při startu | max. 15 s | `WIFI_CONNECT_TIMEOUT_S` |

### Chování při chybách

- **Chybějící senzor při startu:** HAL senzor neinicializuje a pokračuje bez něj. Při čtení jeho nounu se rozsvítí kontrolka **PROG**.
- **Výpadek senzoru za běhu:** chyba komunikace na I2C se zachytí a program běží dál (displej může ukazovat poslední načtené hodnoty).
- **Stav hardwaru:** `V06 N50` ukáže v R1 masku připojených senzorů (oktalově: 1 = HTU21D, 2 = MPU-6050, 4 = QMC5883P), v R2 GPS fix (0/1) a v R3 počet satelitů.
- **GPS bez fixu:** nouny N60–N65 ukazují nuly. Indoor GPS většinou fix nezíská.
- **Wi-Fi nedostupná:** po 15 s se připojování vzdá a DSKY běží dál offline. Hláška se vypíše jen na sériovou konzoli, na panelu ji nevidíte.
- **Neplatný příkaz nebo chybná klávesa:** bliká **OPR ERR**, z chyby se dostanete klávesou **RSET**.

### Nahrání a spuštění

1. Nahraj do Pica firmware MicroPythonu pro **Raspberry Pi Pico 2 W** (soubor `.uf2` z [micropython.org](https://micropython.org/download/RPI_PICO2_W/)): podrž tlačítko BOOTSEL, připoj USB a soubor zkopíruj na disk `RP2350`.
2. Otevři složku `src/` ve **VS Code** s rozšířením **MicroPico**.
3. V `web_config.py` nastav název a heslo Wi-Fi.
4. Spusť příkaz *MicroPico: Upload project to Pico*.
5. Po resetu se automaticky spustí `main.py`.

### Ovládání

Příkaz se zadává jako **VERB → 2 číslice → NOUN → 2 číslice → ENTR**.

| Klávesy | Výsledek |
|---|---|
| `VERB 1 6 NOUN 7 0 ENTR` | průběžně zobrazuje teplotu a vlhkost |
| `VERB 0 6 NOUN 5 0 ENTR` | stav hardwaru (senzory, GPS) |
| `VERB 3 4 ENTR` | ukončí průběžné zobrazení |
| `VERB 3 5 ENTR` | lamp test (všechny LED na 5 s) |
| `VERB 3 7 ENTR 0 2 ENTR` | spustí program P02 (kalkulačka) |
| `RSET` | zruší chybu OPR ERR |

Úplný seznam verbů a nounů: [`src/dokumentace/04_verby_a_nouny.md`](src/dokumentace/04_verby_a_nouny.md)

### Dokumentace kódu (Sphinx)

Dokumentace firmwaru se generuje nástrojem [Sphinx](https://www.sphinx-doc.org/) automaticky z docstringů zdrojových souborů ve složce [`src/`](src/). Podklady pro generování jsou ve složce [`docs/`](docs/):

| Soubor | Obsah |
|---|---|
| [`docs/source/conf.py`](docs/source/conf.py) | konfigurace Sphinxu (cesta k `src/`, rozšíření `autodoc` a `viewcode`, mockování modulů `machine` a `network`) |
| [`docs/source/index.rst`](docs/source/index.rst) | úvodní stránka a obsah |
| [`docs/source/hal.rst`](docs/source/hal.rst) | hardwarová vrstva (`dsky_hal`, `dsky_elements`, `dsky_keypad`, `hw_config`) |
| [`docs/source/system.rst`](docs/source/system.rst) | systémová vrstva (`dsky_system`, `sys_config`) |
| [`docs/source/programy.rst`](docs/source/programy.rst) | programy (`base_program`, `P00`, `P02`, `P99`) |
| [`docs/source/web.rst`](docs/source/web.rst) | webové rozhraní (`dsky_web`, `web_config`) |

Vygenerování HTML dokumentace:

```bash
pip install sphinx sphinx-rtd-theme
cd docs
make html        # Windows: .\make.bat html
```

Výsledek se uloží do `docs/build/html/index.html`.

## Fotky / ukázka

<table>
  <tr>
    <td><img src="pictures/IMG_1879.jpg" alt="Oživování DSKY – všechny desky zapojené na stole"></td>
    <td><img src="pictures/IMG_1880.jpg" alt="Oživování DSKY – rozsvícené kontrolky a LED displej"></td>
  </tr>
</table>

*Oživování elektroniky: hlavní deska s Raspberry Pi Pico (vlevo), deska výstražných kontrolek, LED displej a klávesnice se spínači Cherry MX.*

## Poster

Poster projektu: [DE2_DSKY_poster.pdf](DE2_DSKY_poster.pdf)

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
├── docs/                         # podklady pro dokumentaci Sphinx
│   ├── Makefile, make.bat        # spuštění buildu
│   └── source/                   # conf.py, index.rst, stránky modulů (.rst)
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
│   │   ├── DSKY_led_display.pdf  # schéma zapojení (PDF)
│   │   └── gerber-V7/            # výrobní data (Gerbery a vrtání)
│   ├── lights_keyboard/          # deska kontrolek a klávesnice
│   │   ├── lights_keyboard.kicad_pro
│   │   ├── lights_keyboard.kicad_sch
│   │   ├── lights_keyboard.kicad_pcb
│   │   ├── buttonmatrix.kicad_sch
│   │   ├── external_connections.kicad_sch
│   │   ├── lights.kicad_sch
│   │   ├── lights_keyboard.pdf   # schéma zapojení (PDF)
│   │   └── Gerber Files/         # výrobní data (Gerbery a vrtání)
│   └── main_board/               # hlavní deska
│       ├── main_board.kicad_pro
│       ├── main_board.kicad_sch
│       ├── main_board.kicad_pcb
│       ├── main_board.pdf        # schéma zapojení (PDF)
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

## Licence

Projekt je šířen pod licencí GPL-3.0, viz soubor [LICENSE](LICENSE).
