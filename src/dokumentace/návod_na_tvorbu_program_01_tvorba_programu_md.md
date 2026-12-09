# 1. Tvorba uživatelských programů (`programs/`)
 
Každý program v DSKY (označovaný jako `P00` až `P99`) je samostatná třída dědící z `BaseProgram` (soubor `programs/base_program.py`).

---

## 1.1 Postup přidání nového programu (např. `P01`)

1. **Vytvoř soubor** ve složce `programs/`, např. `programs/p01_sensors.py`.
2. **Vytvoř třídu** dědící z `BaseProgram`, nastav jí unikátní `PROG_ID` (celé číslo `0`–`99`) a `NAME`.
3. **Zaregistruj program** v souboru `programs/__init__.py` do slovníku `PROGRAM_CLASSES` pod jeho `PROG_ID`.
4. **Spuštění na DSKY:** Operátor program spustí zadáním `VERB` `3` `7` `ENTR` `0` `1` `ENTR` (nebo zkráceně `VERB` `3` `7` `NOUN` `0` `1` `ENTR`).

### Ukázka registrace v `programs/__init__.py`

```python
from programs.p00_idle import IdleProgram
from programs.p01_sensors import SensorsProgram

PROGRAM_CLASSES = {
    IdleProgram.PROG_ID: IdleProgram,
    SensorsProgram.PROG_ID: SensorsProgram,
}
```

---

## 1.2 Atributy a metody `BaseProgram` (k přepsání)

Uvnitř každé metody programu máš k dispozici dva hlavní objekty:
* `self.sys` – instance `DSKYSystem` (systémové služby, bezpečný výpis, alarmy).
* `self.hal` – instance `DSKY_HAL` (přímý přístup k senzorům, registrům a LED).

### Třídní atributy

| Atribut | Typ | Výchozí | Popis |
| :--- | :--- | :--- | :--- |
| `PROG_ID` | `int` | `-1` | Číslo programu (`0`–`99`), které se zobrazí v registru `PROG`. |
| `NAME` | `str` | `"BASE"` | Textový název programu (pro přehlednost / ladění). |
| `READABLE_NOUNS` | `tuple[int, ...]` | `()` | N-tice čísel `NOUN`, které uživatel může číst pomocí `V06` (jednorázově) nebo `V16` (živé sledování). Pokud operátor zadá `NOUN`, který zde není, systém vyvolá `OPR ERR`. |
| `WRITABLE_NOUNS` | `dict[int, tuple[int, ...]]` | `{}` | Slovník povolených zápisů. Klíčem je číslo `NOUN`, hodnotou je n-tice povolených `VERB` příkazů (`21`=R1, `22`=R2, `23`=R3, `24`=R1+R2, `25`=R1+R2+R3). Příklad: `{10: (21, 24)}`. |

---

### Metody životního cyklu

#### `on_start(self)`
* **Kdy se volá:** Ihned po přepnutí na tento program (při bootu pro `P00` nebo po `V37`). Registry `R1`–`R3` jsou v tu chvíli zhasnuté.
* **Použití:** Inicializace proměnných programu, zapnutí kontrolek, případně automatické spuštění zobrazení dat přes `self.sys.start_monitor(noun)` nebo `self.sys.show_noun(noun)`.

#### `on_stop(self)`
* **Kdy se volá:** Těsně před ukončením programu, když operátor přepíná na jiný `PROG`.
* **Použití:** Úklid po programu – zhasnutí vlastních alarmových kontrolek (`TEMP`, `STBY`, `ALT`, atd.) nebo podsvícení kláves, které program rozsvítil.

#### `update(self, now_ms)`
* **Kdy se volá:** V každém průchodu hlavní smyčky (`main.py`), přibližně každých $1\text{–}5\text{ ms}$.
* **Parametry:** `now_ms` (`int`) – aktuální čas v milisekundách z `time.ticks_ms()`.
* **Použití:** Výpočty na pozadí, sledování limitů ze senzorů (např. překročení teploty -> zapnutí alarmu `TEMP`), časované události. **Nesmí blokovat!**

---

### Metody pro práci s příkazy (`NOUN` a `VERB`)

#### `read_noun(self, noun)`
* **Kdy se volá:** Když operátor spustí `V06` nebo `V16` (pak se volá periodicky každých `500 ms`) pro `NOUN` uvedený v `READABLE_NOUNS`, nebo když program zavolá `self.sys.show_noun(noun)` / `self.sys.start_monitor(noun)`.
* **Parametry:** `noun` (`int`) – číslo požadovaného `NOUN`.
* **Návratová hodnota:** Musí vrátit **3prvkovou n-tici** `(r1, r2, r3)` nebo `None`:
  * `int` (`-99999` až `99999`) – zobrazí se dekadicky se znaménkem (`+` nebo `-`) a úvodními nulami.
  * `("OCT", int)` (`0` až `32767`) – zobrazí se oktalově (`00000` až `77777`) bez znaménka. Použij pomocnou metodu `self.as_octal(val)`.
  * `None` – daný registr zůstane zhasnutý.
  * Pokud celá metoda vrátí `None`, systém rozsvítí kontrolku `PROG` (chyba dat/senzoru).

#### `write_noun(self, noun, values, modes=None)`
* **Kdy se volá:** Poté, co operátor dokončí zadávání dat pomocí `V21`–`V25` (stiskne `ENTR` u posledního požadovaného registru).
* **Parametry:**
  * `noun` (`int`) – číslo editovaného `NOUN`.
  * `values` (`dict[int, int]`) – slovník zadaných hodnot, kde klíčem je index registru (`1` pro R1, `2` pro R2, `3` pro R3) a hodnotou zadané celé číslo (`int`). Např. při `V24` bude `values = {1: 120, 2: -45}`.
  * `modes` (`dict[int, str]`) – slovník režimů zadání pro jednotlivé registry (`"DEC"` pokud operátor zadal znaménko `+`/`-`, nebo `"OCT"` pokud zadal číslice bez znaménka).
* **Návratová hodnota:** `bool`
  * `True` – data jsou platná a program je přijal.
  * `False` – data jsou mimo povolený rozsah (systém automaticky spustí blikání `OPR ERR`).

#### `on_verb(self, verb, noun)`
* **Kdy se volá:** Když operátor zadá vlastní (nestandardní) `VERB` (tedy jiný než `06`, `16`, `21`–`25`, `35`, `37`).
* **Parametry:**
  * `verb` (`int`) – zadané číslo `VERB`.
  * `noun` (`int | None`) – aktuálně navolený `NOUN` (může být `None`, pokud nebyl zadán).
* **Návratová hodnota:** `bool` – vrať `True`, pokud program tento `VERB` zná a vykonal ho. Pokud vrátíš `False`, systém vyvolá `OPR ERR`.

---

### Metody pro přímé události klávesnice

#### `on_key(self, key)`
* **Kdy se volá:** Při stisku libovolné klávesy ve stavu `IDLE` (tj. mimo zadávání `VERB`/`NOUN`/dat a mimo `RSET`).
* **Parametry:** `key` (`str`) – normalizovaný název klávesy: `"0"`–`"9"`, `"+"`, `"-"`, `"PRO"`, `"CLR"`, `"ENTR"`, `"KEY REL"`.
* **Návratová hodnota:** `bool` – vrať `True`, pokud program klávesu obsloužil. Pokud vrátíš `False` a šlo o číslici nebo `+`/`-`, systém vyvolá `OPR ERR`.

#### `on_proceed(self)`
* **Kdy se volá:** Při stisku klávesy `PRO` ve stavu `IDLE` (pokud ji předtím nespotřebovala metoda `on_key`).
* **Použití:** Potvrzení kroku v programu, přepnutí na další obrazovku/fázi.

#### `on_reset(self)`
* **Kdy se volá:** Při stisku klávesy `RSET` (poté, co systém zhasne `OPR ERR` a `PROG`).
* **Použití:** Zhasnutí vlastních programových alarmů nebo reset vnitřního chybového stavu programu.

---

### Pomocné formátovací metody v `BaseProgram`

* **`self.to_fixed(value, scale=100)`** – Převede desetinné číslo (`float`) na `int` pro zobrazení s pevnou řádovou čárkou (např. teplota `23.45` se `scale=100` vrátí `2345`, což DSKY zobrazí jako `+02345`). Automaticky ořezává do rozsahu `-99999` až `+99999`. Pokud je `value is None`, vrátí `None`.
* **`self.as_octal(value)`** – Zabalí celé číslo do formátu `("OCT", int(value))` pro vrácení z `read_noun()` nebo předání do `self.sys.show_registers()`.

---

## 1.3 Kompletní příklad: `programs/p01_meteo.py`

Tento příklad ukazuje program `P01`, který čte teplotu a vlhkost ze senzoru `HTU21D`, hlídá alarm vysoké teploty (`TEMP`), umožňuje nastavit limit teploty přes `V21 N02` a kalibrovat gyroskop vlastním příkazem `V40`.

```python
"""
programs/p01_meteo.py — P01: Meteostanice a hlídání teplotního limitu.
- N01 (čtení V06/V16): R1 = teplota (°C * 100), R2 = vlhkost (% * 100), R3 = limit teploty (°C * 100)
- N02 (zápis V21):     R1 = nastavení limitu teploty v celých °C (0 až 80)
- V40 (vlastní Verb):  Reset limitu teploty na výchozích 30 °C
"""

import time
import sys_config as sys_cfg
from programs.base_program import BaseProgram


class MeteoProgram(BaseProgram):
    PROG_ID = 1
    NAME = "METEO"

    READABLE_NOUNS = (1, 2)
    WRITABLE_NOUNS = {
        2: (sys_cfg.VERB_LOAD_R1,),  # Povolí V21 N02 (zápis pouze do R1)
    }

    def __init__(self, system, hal):
        super().__init__(system, hal)
        self.temp_limit_c = 30.0
        self._last_check_ms = 0

    def on_start(self):
        # Po spuštění P01 rovnou začneme živě monitorovat N01 (odpovídá V16 N01)
        self.sys.start_monitor(1)

    def on_stop(self):
        # Při odchodu z programu zhasneme kontrolku TEMP
        self.sys.set_alarm(sys_cfg.ALARM_TEMP, False)

    def update(self, now_ms):
        # Kontrola teplotního limitu každých 500 ms (neblokující)
        if time.ticks_diff(now_ms, self._last_check_ms) >= 500:
            self._last_check_ms = now_ms
            if self.hal.htu is not None and self.hal.htu.is_ready():
                temp = self.hal.htu.get_temp()
                if temp is not None and temp > self.temp_limit_c:
                    self.sys.set_alarm(sys_cfg.ALARM_TEMP, True)
                else:
                    self.sys.set_alarm(sys_cfg.ALARM_TEMP, False)

    def read_noun(self, noun):
        if noun == 1:
            if self.hal.htu is None:
                # Senzor není připojen -> systém rozsvítí kontrolku PROG
                return None
            if not self.hal.htu.is_ready():
                # Senzor ještě nedokončil první měření -> zobrazíme nuly
                return (0, 0, self.to_fixed(self.temp_limit_c, scale=100))

            r1 = self.to_fixed(self.hal.htu.get_temp(), scale=100)
            r2 = self.to_fixed(self.hal.htu.get_humidity(), scale=100)
            r3 = self.to_fixed(self.temp_limit_c, scale=100)
            return (r1, r2, r3)

        if noun == 2:
            return (int(self.temp_limit_c), None, None)

        return None

    def write_noun(self, noun, values, modes=None):
        if noun == 2 and 1 in values:
            new_limit = values[1]
            # Validace: povolíme jen rozsah 0 až 80 °C
            if 0 <= new_limit <= 80:
                self.temp_limit_c = float(new_limit)
                # Po uložení znovu spustíme živé sledování N01
                self.sys.start_monitor(1)
                return True
        return False

    def on_verb(self, verb, noun):
        # Vlastní příkaz V40: obnoví výchozí limit 30 °C
        if verb == 40:
            self.temp_limit_c = 30.0
            self.sys.show_noun(2)
            return True
        return False
```