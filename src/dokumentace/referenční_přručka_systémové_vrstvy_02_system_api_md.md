# 2. Referenční příručka systémové vrstvy (`DSKYSystem`)
 
Systémová vrstva (`dsky_system.py`) je uvnitř každého programu dostupná jako atribut **`self.sys`**. Zajišťuje koordinaci mezi operátorem (klávesnicí) a běžícím programem.

---

## 2.1 Zobrazení dat a správa displeje

### `self.sys.show_registers(r1=None, r2=None, r3=None)`
Bezpečně vykreslí hodnoty do datových registrů `R1`, `R2` a `R3`.
* **Chování při psaní operátora:** Pokud operátor právě zadává příkaz (`VERB`, `NOUN`, `PROG` nebo data přes `V21`–`V25`), metoda displej nepřepíše, uloží data do vyrovnávací paměti a rozbliká kontrolku **`KEY REL`**. Jakmile operátor zadávání dokončí nebo stiskne `KEY REL`, data se automaticky zobrazí.
* **Parametry:** `r1`, `r2`, `r3` – každá položka může být:
  * `int` (`-99999` až `99999`) – zobrazí se dekadicky se znaménkem a úvodními nulami.
  * `("OCT", int)` (`0` až `32767`) – zobrazí se oktalově (`00000`–`77777`) bez znaménka (lze vytvořit pomocí `self.as_octal(val)`).
  * `None` – registr zhasne (vodorovná čára `LINE` zůstane svítit).
* **Návratová hodnota:** `bool` (`True` pokud bylo ihned vykresleno, `False` pokud čeká na `KEY REL`).

### `self.sys.clear_registers()`
Zhasne číslice a znaménka ve všech třech datových registrech `R1`, `R2` a `R3` (ekvivalent `show_registers(None, None, None)`).

### `self.sys.show_noun(noun)`
Programově vyvolá jednorázové zobrazení daného `NOUN` (odpovídá zadání `V06 Nxx` operátorem).
* Nastaví registry `VERB` na `06` a `NOUN` na `noun`, zavolá `self.read_noun(noun)` a výsledek zobrazí v `R1`–`R3`. Zastaví případný předchozí živý monitoring (`V16`).
* **Parametry:** `noun` (`int`) – musí být uveden v `READABLE_NOUNS` programu.
* **Návratová hodnota:** `bool` (`True` při úspěchu).

### `self.sys.start_monitor(noun)`
Programově spustí kontinuální živé sledování daného `NOUN` (odpovídá zadání `V16 Nxx` operátorem).
* Nastaví `VERB` na `16`, `NOUN` na `noun` a každých `500 ms` (`sys_cfg.MONITOR_PERIOD_MS`) automaticky volá `read_noun(noun)` a aktualizuje `R1`–`R3` s krátkým bliknutím `COMP ACTY`.
* **Parametry:** `noun` (`int`) – musí být uveden v `READABLE_NOUNS` programu.
* **Návratová hodnota:** `bool` (`True` při úspěchu).

### `self.sys.request_input(verb, noun)`
Programově vyvolá blikající zadávání dat z klávesnice (odpovídá zadání `V21`–`V25` operátorem).
* Rozbliká `VERB`, `NOUN` a postupně příslušné registry `R1`–`R3`. Po dokončení zadání operátorem systém zavolá `write_noun(noun, values, modes)` daného programu.
* **Parametry:**
  * `verb` (`int`) – musí být jeden z `21`, `22`, `23`, `24`, `25` a zároveň musí být povolen pro daný `noun` v `WRITABLE_NOUNS`.
  * `noun` (`int`) – cílový `NOUN`.
* **Návratová hodnota:** `bool` (`True` pokud bylo zadávání spuštěno).

---

## 2.2 Ovládání kontrolek (Alarmů) a přepínání programů

### `self.sys.set_alarm(name, state, blink_period_ms=None)`
Zapne, vypne nebo rozbliká libovolnou stavovou kontrolku (alarm) na panelu.
* **Parametry:**
  * `name` (`str`) – název kontrolky (viz tabulka níže nebo konstanty `sys_cfg.ALARM_*`).
  * `state` (`bool`) – `True` pro zapnutí, `False` pro zhasnutí.
  * `blink_period_ms` (`int | None`) – pokud je zadáno číslo v ms (např. `400`), kontrolka bude neblokujícím způsobem blikat s touto periodou. Pokud je `None`, svítí trvale.

**Dostupné názvy kontrolek (`name`):**
* Levý sloupec: `"NO DAP"`, `"PRIO DISP"`, `"OPR ERR"`, `"KEY REL"`, `"STBY"`, `"NO ATT"`, `"UPLINK ACTY"`
* Pravý sloupec: `"TEMP"`, `"GIMBAL LOCK"`, `"PROG"`, `"RESTART"`, `"TRACKER"`, `"ALT"`, `"VEL"`

### `self.sys.trigger_prog_alarm()`
Rozsvítí kontrolku **`PROG`** (indikace chyby programu nebo odpojeného senzoru). Kontrolku lze zhasnout klávesou `RSET` nebo zavoláním `self.sys.set_alarm("PROG", False)`.

### `self.sys.switch_program(prog_id)`
Ukončí aktuálně běžící program (zavolá jeho `on_stop()`) a spustí nový program podle `prog_id` (odpovídá příkazu `V37`).
* **Parametry:** `prog_id` (`int`) – ID cílového programu zaregistrovaného v `PROGRAM_CLASSES`.
* **Návratová hodnota:** `bool` (`True` při úspěchu, `False` pokud program neexistuje).

---

## 2.3 Vestavěné systémové Verby (obsluhuje `DSKYSystem` automaticky)

Tyto příkazy nemusíš v programech implementovat, systém je řeší sám:

| Příkaz | Význam | Chování systému |
| :--- | :--- | :--- |
| **`V06 Nxx`** | Display Decimal | Jednorázově zavolá `prog.read_noun(xx)` a zobrazí výsledek v `R1`–`R3`. |
| **`V16 Nxx`** | Monitor Decimal | Každých `500 ms` volá `prog.read_noun(xx)` a aktualizuje `R1`–`R3`. |
| **`V21 Nxx`** | Load R1 | Rozbliká `VERB`, `NOUN` a `R1`, načte 1 hodnotu a předá ji do `prog.write_noun()`. |
| **`V22 Nxx`** | Load R2 | Načte hodnotu pro registr `R2`. |
| **`V23 Nxx`** | Load R3 | Načte hodnotu pro registr `R3`. |
| **`V24 Nxx`** | Load R1, R2 | Postupně načte hodnoty pro `R1` a následně `R2`. |
| **`V25 Nxx`** | Load R1, R2, R3 | Postupně načte hodnoty pro všechny tři registry `R1`, `R2` a `R3`. |
| **`V35`** | Lamp Test | Na `5 s` (nebo do stisku `RSET`) rozsvítí všechny segmenty, číslice `8` a kontrolky. Poté obnoví původní stav displeje. |
| **`V37`** | Change Program | Po `V37 ENTR` rozbliká `VERB` a `NOUN` a čeká na 2 číslice `PROG` + `ENTR`. Podporuje i zkrácené `V37 Nxx ENTR`. |

### Pravidla zadávání dat v `V21`–`V25` (DEC vs. OCT)
* **Dekadický vstup (`DEC`):** Operátor musí jako první stisknout znaménko **`+`** nebo **`-`**, a poté až 5 číslic (`0`–`9`). Hodnota se předá do `write_noun` se znaménkem a v `modes` je označena jako `"DEC"`.
* **Oktalový vstup (`OCT`):** Pokud operátor začne rovnou číslicí (bez `+`/`-`), systém přepne registr do osmičkové soustavy (povolí pouze číslice `0`–`7`), převede zadané oktalové číslo na `int` a v `modes` jej označí jako `"OCT"`.