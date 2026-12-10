# 5. Program `P02` — Kalkulačka (`programs/p02_calc.py`)

Program **`P02`** promění DSKY v programátorskou a vědeckou kalkulačku pracující s celými čísly, pevnou řádovou čárkou ($\times 100$) i převody mezi desítkovou (`DEC`) a osmičkovou (`OCT`) soustavou.

---

## 5.1 Registrace a spuštění programu

1. V souboru `programs/__init__.py` přidej import a registraci třídy `CalculatorProgram`:
   ```python
   from programs.p00_idle import IdleProgram
   from programs.p02_calc import CalculatorProgram

   PROGRAM_CLASSES = {
       IdleProgram.PROG_ID: IdleProgram,
       CalculatorProgram.PROG_ID: CalculatorProgram,
   }
   ```
2. Na klávesnici DSKY spusť program zadáním:
   * **`VERB` `3` `7` `ENTR` `0` `2` `ENTR`** (nebo zkráceně **`VERB` `3` `7` `NOUN` `0` `2` `ENTR`**).
3. Ihned po spuštění program automaticky aktivuje **`V24 N01`** (sčítání) a rozbliká registr `R1`, takže můžeš okamžitě zadávat první číslo.

---

## 5.2 Rozložení displeje

| Registr | Význam v kalkulačce | Rozsah hodnot |
| :--- | :--- | :--- |
| **`PROG`** | Číslo programu (`02`) | `02` |
| **`VERB`** | Režim zadávání / zobrazení (`24`, `21`, `22`, `40`, `03`, `06`) | `00`–`99` |
| **`NOUN`** | Zvolená matematická operace (viz tabulka níže) | `01`–`23` |
| **`R1`** | První operand ($A$) | `-99999` až `+99999` |
| **`R2`** | Druhý operand ($B$) *(u unárních operací `N21`–`N23` zhasnutý)* | `-99999` až `+99999` |
| **`R3`** | Vypočtený výsledek | `-99999` až `+99999` |

---

## 5.3 Přehled operací (`NOUN`)

### Skupina 1: Celočíselné operace (`N01`–`N05`)

| NOUN | Operace | Výpočet (`R3`) | Příklad vstupu a výsledku |
| :--- | :--- | :--- | :--- |
| **`N01`** | Sčítání | $R1 + R2$ | `R1 = +00125`, `R2 = +00075` $\rightarrow$ `R3 = +00200` |
| **`N02`** | Odčítání | $R1 - R2$ | `R1 = +00050`, `R2 = +00080` $\rightarrow$ `R3 = -00030` |
| **`N03`** | Násobení | $R1 \times R2$ | `R1 = +00012`, `R2 = +00015` $\rightarrow$ `R3 = +00180` |
| **`N04`** | Celočíselné dělení | $\text{trunc}(R1 / R2)$ | `R1 = +00100`, `R2 = +00003` $\rightarrow$ `R3 = +00033` |
| **`N05`** | Zbytek po dělení (Modulo) | $R1 \bmod R2$ | `R1 = +00100`, `R2 = +00003` $\rightarrow$ `R3 = +00001` |

### Skupina 2: Desetinná čísla s pevnou řádovou čárkou $\times 100$ (`N11`–`N14`)
Všechna čísla jsou zadávána i zobrazena **v setinách** (poslední dvě číslice představují desetinnou část, např. `+00250` = $2.50$, `+00075` = $0.75$).

| NOUN | Operace | Výpočet (`R3`) | Příklad vstupu a výsledku |
| :--- | :--- | :--- | :--- |
| **`N11`** | Sčítání ($\times 100$) | $R1 + R2$ | `+00125` ($1.25$) $+$ `+00250` ($2.50$) $\rightarrow$ `+00375` ($3.75$) |
| **`N12`** | Odčítání ($\times 100$) | $R1 - R2$ | `+00500` ($5.00$) $-$ `+00175` ($1.75$) $\rightarrow$ `+00325` ($3.25$) |
| **`N13`** | Násobení ($\times 100$) | $\text{round}((R1 \times R2) / 100)$ | `+00250` ($2.50$) $\times$ `+00400` ($4.00$) $\rightarrow$ `+01000` ($10.00$) |
| **`N14`** | Dělení ($\times 100$) | $\text{round}((R1 \times 100) / R2)$ | `+01000` ($10.00$) $/$ `+00300` ($3.00$) $\rightarrow$ `+00333` ($3.33$) |

### Skupina 3: Unární operace nad registrem `R1` (`N21`–`N23`)
Zde se zadává pouze hodnota do `R1` (pomocí **`V21 Nxx`**), registr `R2` zůstává zhasnutý.

| NOUN | Operace | Výpočet (`R3`) | Příklad vstupu a výsledku |
| :--- | :--- | :--- | :--- |
| **`N21`** | Druhá odmocnina (celá) | $\text{round}(\sqrt{R1})$ | `R1 = +00144` $\rightarrow$ `R3 = +00012` |
| **`N22`** | Druhá mocnina | $R1^2$ | `R1 = -00015` $\rightarrow$ `R3 = +00225` |
| **`N23`** | Druhá odmocnina ($\times 100$) | $\text{round}(\sqrt{R1 / 100} \times 100)$ | `R1 = +00200` ($2.00$) $\rightarrow$ `R3 = +00141` ($1.41$) |

---

## 5.4 Ovládání a pokročilé funkce

### 1. Nový výpočet (`V24 Nxx`)
* Chceš-li například vynásobit `14 * 6`:
  1. Stiskni **`VERB` `2` `4` `NOUN` `0` `3` `ENTR`**.
  2. Zadej první číslo se znaménkem: **`+` `1` `4` `ENTR`**.
  3. Zadej druhé číslo se znaménkem: **`+` `6` `ENTR`**.
  4. V `R3` se okamžitě zobrazí **`+00084`**.

### 2. Řetězení výpočtů pomocí klávesy `PRO` (`Ans`)
* Pokud chceš s výsledkem v `R3` pokračovat dalším výpočtem (např. k předchozímu výsledku `+00084` přičíst `16`):
  1. Stiskni klávesu **`PRO`** (nebo zadej `VERB 33 ENTR`).
  2. Program automaticky přesune výsledek z `R3` do `R1` (`+00084`) a rozbliká registr `R2`.
  3. Zadej **`+` `1` `6` `ENTR`** a v `R3` získáš **`+00100`**.

### 3. Změna jednoho vstupu (`V21` / `V22`) nebo změna operace (`V40`)
* **Úprava jen jednoho čísla:** Zadej **`VERB` `2` `1` `ENTR`** (změní jen `R1` a přepočítá výsledek) nebo **`VERB` `2` `2` `ENTR`** (změní jen `R2` a přepočítá výsledek).
* **Jiná operace nad stejnými čísly (`V40`):** Máš-li v `R1` a `R2` už zadaná čísla (např. `20` a `5`), zadej **`VERB` `4` `0` `NOUN` `0` `4` `ENTR`** — program okamžitě vydělí stávající `R1` a `R2` bez nutnosti je zadávat znovu.

### 4. Programátorské výpočty (osmičková soustava `OCT`)
* Při zadávání vstupů (`V24`, `V21`, `V22`) platí standardní pravidlo DSKY:
  * Začneš-li znaménkem **`+`** nebo **`-`**, zadáváš číslo **desítkově (`DEC`)**.
  * Začneš-li rovnou číslicí (`0`–`7`) **bez znaménka**, zadáváš číslo **osmičkově (`OCT`)** (můžeš tak sčítat např. oktalové a dekadické číslo dohromady).
* Výsledek v `R3` lze kdykoliv přepnout do osmičkového zobrazení příkazem **`VERB` `0` `3` `NOUN` `0` `1` `ENTR`** a zpět do desítkového pomocí **`VERB` `0` `6` `NOUN` `0` `1` `ENTR`**.

### 5. Chybové stavy (dělení nulou, přetečení, záporná odmocnina)
* Pokud výsledek překročí 5místný rozsah displeje (`-99999` až `+99999`), dojde k dělení nulou nebo k odmocnině ze záporného čísla:
  * Registr `R3` zhasne a rozsvítí se výstražná kontrolka **`PROG`**.
  * Kontrolku zhasneš klávesou **`RSET`** a můžeš opravit vstup pomocí `V21`/`V22` nebo spustit nové zadání přes `V24`.