# Dokumentace Apollo DSKY Firmware (RPi Pico 2 W)
 
Tato dokumentace slouží jako referenční příručka pro vývoj uživatelských programů (`P00`–`P99`) a pochopení architektury firmwaru Apollo DSKY postaveného na mikrokontroléru **Raspberry Pi Pico 2 W** v jazyce MicroPython.

## 1. Architektura projektu

Firmware je rozdělen do čtyř oddělených vrstev, které spolu komunikují přes jasně definovaná rozhraní:

```text
+-------------------------------------------------------------------+
|                           main.py                                 |
|  (Inicializace vrstev a hlavní neblokující servisní smyčka)       |
+---------------------------------+---------------------------------+
                                  |
          +-----------------------+-----------------------+
          v                                               v
+-------------------+                           +-------------------+
|  Systémová vrstva |                           |  Webové rozhraní  |
| (dsky_system.py)  |                           |  (dsky_web.py)    |
|  + sys_config.py  |                           |  + index.html     |
+---------+---------+                           |  + web_config.py  |
          |                                     +---------+---------+
          v                                               |
+-------------------+                                     |
| Programová vrstva |                                     |
|   (programs/*)    |                                     |
+---------+---------+                                     |
          |                                               |
          +-----------------------+-----------------------+
                                  v
+-------------------------------------------------------------------+
|             Hardwarová abstrakční vrstva (HAL)                    |
|  dsky_hal.py -> dsky_elements.py, dsky_keypad.py, hw_config.py    |
+-------------------------------------------------------------------+
```

### Přehled souborů a složek

* **`main.py`** – Vstupní bod aplikace. Vytvoří instance `DSKY_HAL`, `DSKYSystem` a `DSKYWebServer` a v nekonečné smyčce volá jejich metody `update()`.
* **HAL vrstva (`dsky_hal.py`, `dsky_elements.py`, `dsky_keypad.py`, `hw_config.py`)** – Řídí 240bitový posuvný registr (SPI), 3 kanály PWM pro jas, matici klávesnice $4 \times 5$, vestavěnou LED a I2C/UART senzory. Veškeré mapování pinů a bitů je v `hw_config.py`.
* **Systémová vrstva (`dsky_system.py`, `sys_config.py`)** – Chová se jako operační systém (AGC Executive). Zpracovává stisky kláves `VERB`, `NOUN`, `ENTR`, `CLR`, `RSET`, `KEY REL`, řídí blikání, vykonává standardní Verby (`V06`, `V16`, `V21`–`V25`, `V35`, `V37`) a předává řízení aktivnímu programu.
* **Programová vrstva (`programs/`)** – Obsahuje `base_program.py` (rodičovská třída `BaseProgram`), registr programů v `__init__.py` a samotné programy (např. `p00_idle.py`).
* **Webová vrstva (`dsky_web.py`, `index.html`, `web_config.py`)** – Poskytuje webovou stránku s virtuální kopií čelního panelu DSKY. Čte stav z `hal.get_panel_state()` a posílá stisky kláves přes `hal.inject_key()`.

---

## 2. Jak je dokumentace rozdělena

1. **[01_tvorba_programu.md](01_tvorba_programu.md)** – Krok za krokem návod, jak vytvořit a zaregistrovat nový program (např. `p01`), životní cyklus programu, práce s `NOUN`, `VERB` a kompletní příklady kódu.
2. **[02_system_api.md](02_system_api.md)** – Kompletní referenční příručka třídy `DSKYSystem` (`self.sys`), kterou programy používají pro bezpečný zápis na displej, spouštění monitoringu a ovládání alarmů.
3. **[03_hal_api.md](03_hal_api.md)** – Kompletní referenční příručka třídy `DSKY_HAL` (`self.hal`), registrů, LED kontrolek, jasu a všech senzorů (HTU21D, MPU6050, QMC5883P, GPS NEO-6M).

---

## 3. Zlatá pravidla pro psaní programů

1. **Nikdy neblokuj smyčku:** V metodách programu (`on_start`, `update`, `read_noun`, `write_noun`, `on_verb`) **nikdy nepoužívej** `time.sleep()` ani dlouhé `while` cykly. Blokování zastaví skenování klávesnice, blikání displeje, vyčítání senzorů i webový server. Pro časování používej `time.ticks_ms()` a `time.ticks_diff()`.
2. **Zapisuj do `R1`–`R3` přes `self.sys`:** Pro zobrazení dat v registrech `R1`, `R2`, `R3` používej `self.sys.show_registers(...)`. Systém tak ohlídá, zda operátor zrovna nepíše příkaz z klávesnice (a případně rozbliká kontrolku `KEY REL`).
3. **Senzory mohou být odpojené:** Před čtením z `self.hal.htu`, `self.hal.mpu` nebo `self.hal.mag` vždy zkontroluj `is not None`. Pokud senzor nebyl při startu detekován, jeho atribut v `HAL` je `None`.