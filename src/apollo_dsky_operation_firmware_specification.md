# Apollo Guidance Computer (AGC) DSKY — Operation & Firmware Specification

## 1. Purpose & Context
This document serves as a behavioral and UI/UX specification for implementing a functional **Apollo DSKY (Display and Keyboard)** replica on a **Raspberry Pi Pico**. 

The goal is to preserve the **authentic user interaction, state machine, and visual feedback** of the original Apollo Guidance Computer interface, while replacing the original spaceflight software with **custom user programs** (e.g., temperature sensor readout, calculator, clock, etc.).

---

## 2. Interface Layout

### 2.1 Numeric Displays
The DSKY has two main display areas:
*   **2-Digit Registers (Unsigned, 00–99):**
    *   `PROG` (Program): Displays the currently running major program number.
    *   `VERB`: Displays the current action/command code.
    *   `NOUN`: Displays the current data object/register target code.
*   **5-Digit Data Registers (`R1`, `R2`, `R3`):**
    *   Each register has a leading **Sign Indicator** (`+`, `-`, or `blank`) followed by **5 numeric digits** (`00000`–`99999`).
    *   *Note:* There are **no decimal points** on a DSKY. Decimal scaling is implied by the Noun (e.g., `24.5°C` is displayed as `+00245` or `+02450` depending on the Noun's fixed-point definition).

### 2.2 Status & Warning Lamps (Annunciators)
*   **`COMP ACTY` (Computer Activity):** Flashes or illuminates whenever the computer is actively processing a command, updating a display, or running a background loop.
*   **`OPR ERR` (Operator Error):** Flashes when the user enters an invalid Verb, Noun, Program, or out-of-range data. Cleared by pressing `RSET`.
*   **`KEY REL` (Key Release):** Flashes when a background program wants to take control of the display, but the user is currently typing. Pressing `KEY REL` hands the display back to the system.
*   **`PROG` (Program Alarm):** Illuminates on software/hardware faults (e.g., sensor disconnected, division by zero). Cleared by `RSET`.
*   **`STBY` (Standby):** Illuminates in low-power/sleep mode.
*   **`TEMP` (Temperature):** Can be repurposed to indicate a temperature threshold alert from the connected thermometer.
*   *(Other original lamps like `UPLINK ACTY`, `NO ATT`, `GIMBAL LOCK`, `TRACKER`, `ALT`, `VEL`, `RESTART` can be used for custom status indicators or illuminated during Lamp Test).*

### 2.3 Keypad (19 Keys)
*   **Numeric:** `0`–`9`
*   **Signs:** `+`, `-`
*   **Command / Control:** `VERB`, `NOUN`, `ENTR`, `CLR`, `PRO`, `KEY REL`, `RSET`

---

## 3. Core Operating Paradigm: PROG, VERB, NOUN

The DSKY operates using a **Verb–Noun** grammar, similar to a command-line interface:
*   **`PROG` (Major Mode):** The active application or mode (e.g., `P00` = Idle/Standby, `P10` = Thermometer Mode, `P20` = Calculator Mode).
*   **`VERB` (Action):** *What* to do (e.g., Display data, Monitor data continuously, Load/Input data, Change Program, Run Lamp Test).
*   **`NOUN` (Subject):** *What data* the Verb acts upon (e.g., Current Temperature, Min/Max Temperature, Calculator Operands).

---

## 4. Key Functions & Behavior

| Key | Function |
| :--- | :--- |
| **`VERB`** | Puts the DSKY into **Verb Entry Mode**. Blanks the `VERB` display and waits for 2 digits. |
| **`NOUN`** | Puts the DSKY into **Noun Entry Mode**. Blanks the `NOUN` display and waits for 2 digits. |
| **`0`–`9`** | Enters digits sequentially from left to right into the active field (`VERB`, `NOUN`, or `R1`/`R2`/`R3`). |
| **`+` / `-`** | Used at the **start** of data entry into `R1`–`R3` to specify a **Decimal** number. (If omitted, input is treated as **Octal** on the real AGC; see Section 5.3). |
| **`ENTR`** | Executes the entered `VERB`/`NOUN` command, or confirms the numeric value typed into a data register. |
| **`CLR`** | Clears the **current** data entry register (`R1`, `R2`, or `R3`) during input so the user can retype it. Does not cancel the entire Verb/Noun command. |
| **`PRO`** | **Proceed.** Confirms a flashing prompt without changing data, advances to the next step in a program, or acknowledges a standby state. |
| **`KEY REL`** | **Key Release.** Releases the display from user keyboard control back to the running background program. Stops `KEY REL` lamp flashing. |
| **`RSET`** | **Reset.** Turns off warning/error lamps (`OPR ERR`, `PROG`, etc.). Does **not** reboot the computer or stop the running `PROG`. |

---

## 5. Input & Output Workflows (State Machine)

### 5.1 Standard Command Execution
To run a command:
1. User presses **`VERB`**. The `VERB` display blanks.
2. User types 2 digits (e.g., `1`, `6`). `VERB` shows `16`.
3. *(If the Verb requires a Noun)* User presses **`NOUN`**. The `NOUN` display blanks.
4. User types 2 digits (e.g., `0`, `1`). `NOUN` shows `01`.
5. User presses **`ENTR`**.
   *   If the Verb/Noun combination is valid, `COMP ACTY` blinks and the command executes.
   *   If invalid, **`OPR ERR`** starts flashing. The user must press `RSET` and try again.

### 5.2 Reading Data (Static vs. Monitoring)
Following authentic Apollo conventions:
*   **Static Display (`V06` — Display Decimal in R1, R2, R3):**
    *   Example: `V06 N01 ENTR` takes a single snapshot of Noun 01's data and displays it in `R1`, `R2`, `R3`. It does not auto-update.
*   **Continuous Monitoring (`V16` — Monitor Decimal in R1, R2, R3):**
    *   Example: `V16 N01 ENTR` continuously refreshes `R1`, `R2`, `R3` (e.g., every 500ms or 1000ms) with live data (ideal for a live thermometer or clock).
    *   `COMP ACTY` briefly pulses on each refresh.
    *   Monitoring continues until another Verb is executed or the program changes.

### 5.3 Entering / Loading Data (Flashing Verb & Noun)
When the computer needs numeric input from the user—either requested by a running Program or initiated by the user via a Load Verb (`V21` = Load R1, `V22` = Load R2, `V23` = Load R3, `V25` = Load R1, R2, R3):

1. **Prompt State:** The `VERB` and `NOUN` displays **flash** simultaneously (approx. 1–2 Hz) to signal *"Waiting for operator input."*
2. **Active Register:** The target register (e.g., `R1`) blanks out (or shows the cursor position) and awaits input.
3. **Typing Data:**
   *   **Decimal Entry:** The user presses `+` or `-` first, followed by up to 5 digits. (e.g., `+`, `0`, `0`, `2`, `5`, `0`).
   *   **Octal / Unsigned Entry (Optional):** If the user starts typing digits without `+` or `-`, the real AGC treats it as an unsigned octal number (digits `8` and `9` trigger `OPR ERR`). *For custom Pico apps like a calculator, you may optionally allow unsigned decimal entry or strictly enforce `+`/`-` for authenticity.*
   *   **Correction:** Pressing **`CLR`** clears the currently edited register so the user can re-enter it.
4. **Confirmation:** User presses **`ENTR`**.
   *   If loading multiple registers (`V25`), the system saves `R1`, blanks `R2`, and keeps `VERB`/`NOUN` flashing until `R2` and `R3` are entered.
   *   Once all required registers are entered, `VERB`/`NOUN` stop flashing, and the program processes the data.

### 5.4 Changing Programs (`V37`)
On the AGC, programs are switched using **Verb 37**:
1. User presses **`VERB` `3` `7` `ENTR`**.
2. `VERB` and `NOUN` **flash** (or `NOUN` blanks and waits for 2 digits).
3. User types the 2-digit Program number (e.g., `1` `0` for `P10`) and presses **`ENTR`**.
4. The `PROG` display updates to `10`, and the new program initializes.
*(Shortcut supported on real AGC: `VERB` `3` `7` `NOUN` `1` `0` `ENTR` also works).*

### 5.5 Lamp Test (`V35`)
*   Pressing **`VERB` `3` `5` `ENTR`** illuminates all display segments as `8`s (with `+` signs) and turns on/flashes all indicator lamps for ~5 seconds to verify hardware health, then restores the previous display.

### 5.6 Error Handling (`OPR ERR`)
Trigger `OPR ERR` (flashing lamp) when:
*   An undefined Verb, Noun, or Program is entered.
*   A Verb is used with an incompatible Noun (e.g., trying to Load `V21` into a read-only sensor Noun).
*   A key is pressed out of sequence (e.g., pressing `0`–`9` when not in Verb, Noun, or Data Entry mode).
*   **Recovery:** Pressing **`RSET`** turns off `OPR ERR` and resets the input parser to idle.

---

## 6. Architecture Guidelines for Raspberry Pi Pico Firmware

To make the codebase clean, modular, and easy to extend with custom features (thermometer, calculator, etc.), structure the firmware into three decoupled layers:

### 6.1 Hardware Abstraction Layer (HAL)
*   Handles keypad matrix scanning with debouncing.
*   Handles 7-segment display multiplexing / LED driver communication (e.g., MAX7219, TM1637, or shift registers).
*   Handles non-blocking blinking timers (for `VERB`/`NOUN` flash, `OPR ERR` flash, `COMP ACTY` pulse).

### 6.2 DSKY UI State Machine
Manages the authentic input/output flow independently of what the programs actually do:
*   **States:** `IDLE`, `ENTER_VERB`, `ENTER_NOUN`, `ENTER_DATA_R1`, `ENTER_DATA_R2`, `ENTER_DATA_R3`, `LAMP_TEST`, `ERROR`.
*   Maintains the display buffers (`prog`, `verb`, `noun`, `r1`, `r2`, `r3`, `lamps`).
*   Routes completed commands `(verb, noun)` to a central **Command Dispatcher**.

### 6.3 Extensible Verb / Noun / Program Registry
Keep standard system Verbs authentic, and map custom features to Nouns and Programs:

#### Recommended Standard Verbs (Keep Authentic)
*   `V06`: Display Decimal (Snapshot)
*   `V16`: Monitor Decimal (Live refresh)
*   `V21`: Load R1
*   `V22`: Load R2
*   `V23`: Load R3
*   `V25`: Load R1, R2, R3
*   `V35`: Lamp Test
*   `V37`: Change Program (`PROG`)

#### Example Custom Programs & Nouns
*   **`P00` — Idle / Standby:** Default state on boot.
*   **`P10` — Thermometer / Weather Station:**
    *   `N10` (Read-only): `R1` = Current Temp ($\times 100$, e.g., `+02345` = $23.45^\circ\text{C}$), `R2` = Min Temp, `R3` = Max Temp.
    *   `N11` (Read/Write): `R1` = High Temp Alarm Threshold (triggers `TEMP` lamp if exceeded).
    *   *Usage:* `V37 N10 ENTR` starts `P10` and automatically runs `V16 N10` (live monitoring).
*   **`P20` — Calculator:**
    *   `N20`: Addition (`R1` + `R2` -> `R3`)
    *   `N21`: Subtraction (`R1` - `R2` -> `R3`)
    *   `N22`: Multiplication (`R1` $\times$ `R2` -> `R3`)
    *   `N23`: Division (`R1` / `R2` -> `R3`; triggers `PROG` alarm on divide-by-zero)
    *   *Usage:* User selects `V25 N20 ENTR` (or `P20` prompts automatically with flashing `V21`/`V22`), enters `+00015 ENTR`, `+00027 ENTR`, and `R3` displays `+00042`.