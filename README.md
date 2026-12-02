# DE2-DSKY

**8. Apollo DSKY console maquette**: maketa ovládacího rozhraní DSKY z kosmické lodi Apollo.

## O DSKY

**DSKY** (Display and Keyboard) bylo uživatelské rozhraní palubního počítače **Apollo Guidance Computer (AGC)**, vyvinutého v MIT Instrumentation Laboratory. Prostřednictvím DSKY komunikovali astronauti s počítačem během letů na Měsíc.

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

![Blokové schéma obvodu](pictures/blok_shem_obvodu.png)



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

- Jazyk / platforma: MicroPython
- Knihovny: [doplnit]

## Fotky / ukázka

-

## Zdroje a inspirace

- https://github.com/rrainey/DSKY-digital-indicator-replica/tree/master
- https://github.com/Apollo-Replica/DSKY/tree/main
- https://github.com/ManoDaSilva/AGC_DSKY_Replica

## Tým

|Jméno|GitHub|Role|
|-------|--------|------|
| Adam Šimůnek | [@adamsim10](https://github.com/adamsim10) | - |
| Jan Pikner | [@HansJ69](https://github.com/HansJ69) | - |
| Jan Mareš | [@Error-30](https://github.com/Error-30) | - |

## Struktura repozitáře

```
DE2-DSKY/
├── docs/                         # prostor pro dokumentaci (zatím prázdný)
├── models/                       # prostor pro 3D modely (zatím prázdný)
├── pictures/                     # obrázky a schémata použité v README
│   ├── blok_shem_obvodu.png
│   ├── dsky_interface.png
│   └── dsky_interface_diagram.png
├── pcb/                          # návrhy desek v KiCadu
│   ├── led_display/              # deska LED displeje
│   │   ├── DSKY_led_display.kicad_pro
│   │   ├── DSKY_led_display.kicad_sch
│   │   ├── DSKY_led_display.kicad_pcb
│   │   └── DSKY_led_display.pdf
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
│       └── main_board.kicad_pcb
├── src/                          # prostor pro firmware (zatím prázdný)
│   └── .gitkeep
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
