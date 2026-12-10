# 4. Přehled příkazů (`VERB`) a adres dat (`NOUN`)

Tento dokument navazuje na [02_system_api.md](02_system_api.md) a shrnuje všechny vestavěné příkazy **`VERB`** (`01`–`37`) i globální adresy senzorů a systému **`NOUN`** (`N50`–`N91`), které jsou dostupné v každém programu (`P00`–`P99`).

---

## 4.1 Seznam příkazů `VERB`

### Zobrazení dat (jednorázový snímek)

| VERB | Název | Cílové registry | Popis |
| :--- | :--- | :--- | :--- |
| **`V01`** | Display Octal R1 | `R1` | Jednorázově zobrazí osmičkovou (oktalovou) hodnotu v `R1` (`00000`–`77777`), `R2` a `R3` zhasne. |
| **`V02`** | Display Octal R2 | `R2` | Jednorázově zobrazí osmičkovou hodnotu v `R2`, `R1` a `R3` zhasne. |
| **`V03`** | Display Octal R3 | `R3` | Jednorázově zobrazí osmičkovou hodnotu v `R3`, `R1` a `R2` zhasne. |
| **`V04`** | Display Octal R1–R2 | `R1`, `R2` | Jednorázově zobrazí osmičkovou hodnotu v `R1` a `R2`, `R3` zhasne. |
| **`V05`** | Display Octal R1–R3 | `R1`, `R3` | Jednorázově zobrazí osmičkovou hodnotu v `R1` a `R3`, `R2` zhasne. |
| **`V06`** | Display Decimal | `R1`, `R2`, `R3` | Jednorázově zobrazí desítkové hodnoty se znaménkem ve všech třech registrech `R1`–`R3`. |
| **`V07`** | Display Double Precision | `R1`, `R2` | Jednorázově zobrazí 10místnou desítkovou hodnotu s dvojitou přesností (`DP`) rozdělenou do `R1` (horních 5 cifer) a `R2` (dolních 5 cifer), `R3` zhasne. |

### Kontinuální sledování dat (Monitor)

| VERB | Název | Cílové registry | Popis |
| :--- | :--- | :--- | :--- |
| **`V11`** | Monitor Octal R1 | `R1` | Periodicky (`500 ms`) aktualizuje osmičkovou hodnotu v `R1`. |
| **`V12`** | Monitor Octal R2 | `R2` | Periodicky aktualizuje osmičkovou hodnotu v `R2`. |
| **`V13`** | Monitor Octal R3 | `R3` | Periodicky aktualizuje osmičkovou hodnotu v `R3`. |
| **`V14`** | Monitor Octal R1–R2 | `R1`, `R2` | Periodicky aktualizuje osmičkové hodnoty v `R1` a `R2`. |
| **`V15`** | Monitor Octal R1–R3 | `R1`, `R3` | Periodicky aktualizuje osmičkové hodnoty v `R1` a `R3`. |
| **`V16`** | Monitor Decimal | `R1`, `R2`, `R3` | Periodicky aktualizuje desítkové hodnoty v `R1`, `R2` a `R3` (s bliknutím `COMP ACTY`). |
| **`V17`** | Monitor Double Precision | `R1`, `R2` | Periodicky aktualizuje 10místnou desítkovou hodnotu s dvojitou přesností (`DP`) v `R1` a `R2`. |

### Zadávání dat (Load)

| VERB | Název | Cílové registry | Popis |
| :--- | :--- | :--- | :--- |
| **`V21`** | Load R1 | `R1` | Rozbliká `VERB`, `NOUN` a `R1` a načte novou hodnotu do `R1`. |
| **`V22`** | Load R2 | `R2` | Načte novou hodnotu do `R2`. |
| **`V23`** | Load R3 | `R3` | Načte novou hodnotu do `R3`. |
| **`V24`** | Load R1–R2 | `R1`, `R2` | Postupně načte hodnoty do `R1` a po potvrzení (`ENTR`) do `R2`. |
| **`V25`** | Load R1–R2–R3 | `R1`, `R2`, `R3` | Postupně načte hodnoty do `R1`, `R2` a `R3`. |

*(Poznámka k formátu vstupu: stisk `+` nebo `-` na začátku přepne registr do desítkové soustavy `DEC`, zadání číslice bez znaménka zapíše hodnotu v osmičkové soustavě `OCT`.)*

### Systémové a řídicí příkazy

| VERB | Název | Vyžaduje `NOUN` | Popis |
| :--- | :--- | :--- | :--- |
| **`V27`** | Display Fixed Memory | Ne | Kontrola pevné paměti (ROM) – zobrazí `R1` = ID běžícího programu, `R2` = počet registrovaných programů, `R3` = verze ROM firmwaru v oktalu (`00104`). |
| **`V32`** | Recycle Program | Ne | Zastaví monitoring a vrátí běžící program na začátek kroku (zavolá `prog.on_recycle()`, výchozí chování spustí `on_start()`). |
| **`V33`** | Proceed | Ne | Pokračuje v běhu programu bez zadávání dat (stejný účinek jako klávesa `PRO`, zavolá `prog.on_proceed()`). |
| **`V34`** | Terminate | Ne | Ukončí probíhající operaci a živý monitoring (`V11`–`V17`), zhasne `NOUN` i registry `R1`–`R3` a zavolá `prog.on_terminate()`. |
| **`V35`** | Lamp Test | Ne | Na `5 s` (nebo do stisku `RSET`) rozsvítí všechny segmenty (`8`), znaménka, alarmy i podsvícení kláves, poté obnoví původní stav displeje. |
| **`V36`** | Fresh Start | Ne | Měkký restart DSKY – zhasne všechny kontrolky, vymaže stav a přepne zpět na výchozí program `P00`. |
| **`V37`** | Change Program | Volitelně | Přepne na jiný program (`V37 ENTR xx ENTR` nebo zkráceně `V37 Nxx ENTR`). |

---

## 4.2 Globální adresy `NOUN` (`N50`–`N91`)

Tyto adresy jsou zabudovány přímo v systémové vrstvě (`DSKYSystem`), takže je lze zobrazit přes `V01`–`V07` nebo živě sledovat přes `V11`–`V17` **v libovolném aktivním programu**. Rozsah `N01`–`N49` zůstává plně vyhrazen pro vlastní Nouny jednotlivých programů (např. `N01` v `P00`, `N01`–`N02` v `P01`).

### Systém a diagnostika (`N50`–`N53`)

| NOUN | Popis | Registr `R1` | Registr `R2` | Registr `R3` | Příklad použití |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`N50`** | Stav hardwaru a senzorů | Bitová maska I2C senzorů v `OCT` (`1`=HTU, `2`=MPU, `4`=MAG) | GPS fix (`+00001` = ano, `+00000` = ne) | Počet GPS satelitů (`0`–`99`) | `V16 N50` |
| **`N51`** | Jas panelu (`PWM`) | Jas `DISPLAY` (`0`–`100` %) | Jas `ALARM` (`0`–`100` %) | Jas `KEYBOARD` (`0`–`100` %) | `V06 N51`, `V21 N51` |
| **`N52`** | Doba běhu Pica (Uptime) | Hodiny od startu Pica | Minuty (`0`–`59`) | Sekundy (`0`–`59`) | `V16 N52` |
| **`N53`** | Doba běhu programu | Hodiny od spuštění `PROG` | Minuty (`0`–`59`) | Sekundy (`0`–`59`) | `V16 N53` |

*(U `N51` lze jas také měnit z klávesnice pomocí `V21 N51` až `V25 N51` zadáním hodnoty `+00000` až `+00100`.)*

### GPS přijímač `GPS_NEO6M` (`N60`–`N65`)

| NOUN | Popis | Registr `R1` | Registr `R2` | Registr `R3` | Doporučený příkaz |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`N60`** | GPS Poloha (základní) | Zeměpisná šířka `lat` ($^\circ \times 100$) | Zeměpisná délka `lon` ($^\circ \times 100$) | Nadmořská výška ($\text{m}$) | `V16 N60` |
| **`N61`** | GPS Šířka s dvojitou přesností | Horních 5 cifer `lat` ($\times 100\,000$) | Dolních 5 cifer `lat` ($\times 100\,000$) | Počet satelitů (při `V06`/`V16`) | `V17 N61` |
| **`N62`** | GPS Délka s dvojitou přesností | Horních 5 cifer `lon` ($\times 100\,000$) | Dolních 5 cifer `lon` ($\times 100\,000$) | Počet satelitů (při `V06`/`V16`) | `V17 N62` |
| **`N63`** | GPS Rychlost a kurz | Rychlost ($\text{km/h} \times 10$) | Kurz ($^\circ \times 10$, `0`–`3600`) | Nadmořská výška ($\text{m}$) | `V16 N63` |
| **`N64`** | GPS Čas (UTC) | Hodina UTC (`0`–`23`) | Minuta UTC (`0`–`59`) | Sekunda UTC (`0`–`59`) | `V16 N64` |
| **`N65`** | GPS Datum (UTC) | Den (`1`–`31`) | Měsíc (`1`–`12`) | Rok (např. `+02026`) | `V06 N65` |

### Teploměr a vlhkoměr `HTU21D` (`N70`–`N71`)

| NOUN | Popis | Registr `R1` | Registr `R2` | Registr `R3` | Doporučený příkaz |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`N70`** | Teplota a vlhkost | Teplota `HTU21D` ($^\circ\text{C} \times 100$) | Relativní vlhkost ($\% \times 100$) | Teplota čipu `MPU6050` ($^\circ\text{C} \times 100$) | `V16 N70` |
| **`N71`** | Surová data `HTU21D` | `temp_raw` (16bit) | `humidity_raw` (16bit) | Připraveno (`1` = ano, `0` = ne) | `V06 N71` / `V04 N71` |

### Akcelerometr a gyroskop `MPU6050` (`N80`–`N82`)

| NOUN | Popis | Registr `R1` | Registr `R2` | Registr `R3` | Doporučený příkaz |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`N80`** | Akcelerometr (osy X, Y, Z) | Zrychlení $a_x$ ($\text{mg}$, $1\text{ g} = 1000$) | Zrychlení $a_y$ ($\text{mg}$) | Zrychlení $a_z$ ($\text{mg}$) | `V16 N80` |
| **`N81`** | Gyroskop (osy X, Y, Z) | Úhlová rychlost $g_x$ ($^\circ/\text{s} \times 10$) | Úhlová rychlost $g_y$ ($^\circ/\text{s} \times 10$) | Úhlová rychlost $g_z$ ($^\circ/\text{s} \times 10$) | `V16 N81` |
| **`N82`** | Celkové přetížení a teplota | Celkové zrychlení $\lvert \vec{a} \rvert$ ($\text{mg}$) | Vnitřní teplota čipu ($^\circ\text{C} \times 100$) | Celková úhlová rychlost $\lvert \vec{g} \rvert$ ($^\circ/\text{s} \times 10$) | `V16 N82` |

### Magnetometr `QMC5883P` (`N90`–`N91`)

| NOUN | Popis | Registr `R1` | Registr `R2` | Registr `R3` | Doporučený příkaz |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`N90`** | Magnetické pole (X, Y, Z) | Indukce $B_x$ ($\mu\text{T} \times 10$) | Indukce $B_y$ ($\mu\text{T} \times 10$) | Indukce $B_z$ ($\mu\text{T} \times 10$) | `V16 N90` |
| **`N91`** | Magnetický kompas | Azimut v rovině XY ($^\circ \times 10$, `0`–`3599`) | Celková intenzita pole $\lvert \vec{B} \rvert$ ($\mu\text{T} \times 10$) | Surová hodnota osy X (`raw_x`) | `V16 N91` |

*(Pokud některý z I2C senzorů není připojený a pokusíš se vyčíst jeho `NOUN`, systém automaticky rozsvítí kontrolku **`PROG`**, kterou lze zhasnout klávesou `RSET`.)*