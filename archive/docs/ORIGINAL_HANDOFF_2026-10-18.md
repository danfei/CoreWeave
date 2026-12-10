> HISTORICAL HANDOFF — not current operating instructions. See ../../README.md.

> **2026-10-19 continuation:** Read `docs/PROJECT_STATUS.md` first for the latest verified firmware/UI state and next tasks. The original hardware handoff below is preserved; LED status, mode count, and rotary direction have since changed.

# CoreWeave / 织码 — Codex Handoff

**Snapshot:** 2026-10-18<br>
**Project:** interactive Apollo-style core-rope-memory reader/computer<br>
**MCU:** RP2040 / Pico-compatible board, MicroPython<br>
**Current hardware status:** Mainboard + removable CoreCards + LCD/button/rotary are assembled; newest 2×74HC595 LED Panel has just been connected and still needs a direct hardware demo/verification before it is merged into the final firmware.

> This document is the canonical state. Historical schematics/images in `assets/` may show superseded details. Prefer the decisions and corrections below when they conflict with older images.

## 1. Product concept

CoreWeave is an interactive core-rope-memory exhibit. Two removable passive magnetic cards are inserted at once:

- **PROGRAM card**: 8 addresses × 8 bits, read-only, physically programmed by whether an address wire passes through each ferrite core.
- **DATA card**: electrically identical to PROGRAM card; the slot determines its role.

Each card has:

- 8 ferrite cores = `D7 ... D0` from left to right.
- 8 address/program wires = `BYTE0 ... BYTE7`.
- Each sense core has an approximately 10-turn fixed sense winding.
- One selected `BYTE` wire is pulsed. If the wire passes through a core, the sense channel should produce a detectable pulse.

Example: `H = 0x48 = 01001000`. The selected address wire passes through D6 and D3, and bypasses all other cores.

The user-facing modes are:

1. `TEXT`
2. `HEX`
3. `BINARY`
4. `RUN`

In ordinary modes, LEDs display the selected PROGRAM and DATA bytes. In RUN mode, the top row displays the instruction register (`IR`) and the bottom row displays the accumulator (`ACC`).

## 2. Critical current design constraints

- Do **not** add ICs merely to save GPIO on the mainboard.
- Preserve the already validated magnetic sense topology rather than redesigning it for elegance.
- CoreCards should remain **fully passive**.
- No resistor arrays.
- Prefer complete, practical MicroPython test programs.
- When debugging hardware, isolate one layer at a time and keep the LED subsystem off during magnetic sensing if needed.
- The latest LED board intentionally uses two 74HC595 devices because this materially improves LED behavior and frees a UART pair.

## 3. RP2040 GPIO map — current intended final map

| GPIO | Function |
|---|---|
| GP0–GP7 | BYTE0–BYTE7 AO3400A drive gates |
| GP8 | PROGRAM card detect, active low |
| GP9 | DATA card detect, active low |
| GP10 | MODE button, active low |
| GP11 | LCD1602 RS |
| GP12 | LCD1602 E |
| GP13 | LCD1602 D4 |
| GP14 | LCD1602 D5 |
| GP15 | LCD1602 D6 |
| GP16 | LCD1602 D7 |
| GP17 | 74HC165 `/PL` / parallel load |
| GP18 | 74HC165 shift clock |
| GP19 | final 74HC165 QH serial data |
| GP20 | reserved/freed for UART1 TX to future ESP32-S3 external display controller |
| GP21 | reserved/freed for UART1 RX from future ESP32-S3 external display controller |
| GP22 | NEW LED Panel 74HC595 LATCH/RCLK |
| GP26 | NEW LED Panel 74HC595 CLOCK/SRCLK |
| GP27 | NEW LED Panel 74HC595 DATA/SER |
| GP28 | 8-position rotary ADC ladder |

The **old** Charlieplex LED Panel used GP20/21/22/26/27. It is superseded by the new 74HC595 panel, but old firmware is included for reference.

## 4. Power architecture

Formal operating power is regulated external 5 V. USB is primarily for MicroPython programming/debug.

- External 5 V -> `+5V_DRIVE` directly for core-drive pulse reservoir and card drive.
- External 5 V -> 1N5817 Schottky -> Pico `VSYS` (Pin 39).
- Do **not** route core-drive current through the 1N5817/VSYS path.
- ~1000 µF bulk capacitor should be on EXT_5V / +5V_DRIVE **before** D17.
- Two separate 10 Ω current-limiting resistors are used, one for PROGRAM card common and one for DATA card common.
- Shared ground everywhere.

Important operational lesson: with USB only, Pico/LCD/debug can appear normal while the magnetic core drive is dead. Always verify external 5 V during magnetic tests.

## 5. CoreCard connector — canonical mapping

Physical connector: 24-position card-edge connector, 3.96 mm pitch, 12 contacts per side.

### A side — drive

| Contact | Signal |
|---|---|
| A1 | PGM_COMMON |
| A2 | PGM_COMMON |
| A3 | BYTE0 |
| A4 | BYTE1 |
| A5 | BYTE2 |
| A6 | BYTE3 |
| A7 | BYTE4 |
| A8 | BYTE5 |
| A9 | BYTE6 |
| A10 | BYTE7 |
| A11 | SENSE_COMMON / GND |
| A12 | SENSE_COMMON / GND |

### B side — sense

| Contact | Signal |
|---|---|
| B1 | SENSE_D7 |
| B2 | SENSE_D6 |
| B3 | SENSE_D5 |
| B4 | SENSE_D4 |
| B5 | SENSE_D3 |
| B6 | SENSE_D2 |
| B7 | SENSE_D1 |
| B8 | SENSE_D0 |
| B9 | SENSE_COMMON / GND |
| B10 | CARD_DETECT |
| B11 | NC |
| B12 | NC |

Card Detect shorts to SENSE_COMMON/GND on the card. Mainboard inputs GP8/GP9 use pull-ups: no card = HIGH, inserted = LOW.

Recommended contact geometry from prior design work: finger width ~2.5 mm, length ~8 mm, hard gold preferred, card-detect finger may be ~6 mm so it mates last/breaks first. Verify exact connector PCB thickness before fabrication.

## 6. Drive stage

Eight independent AO3400A N-MOSFETs are retained, one for each BYTE line.

Per channel:

```text
RP2040 GPIO -> 100R -> AO3400A gate
                    gate -> 10k -> GND
AO3400A source -> GND
AO3400A drain  -> BYTE0..BYTE7 shared by both card slots
```

High side:

```text
+5V_DRIVE -> 10R -> PROGRAM_COMMON_P
+5V_DRIVE -> 10R -> PROGRAM_COMMON_D
```

The two cards share BYTE0..7 low-side lines, so both cards are excited at the selected address simultaneously. Software simply uses the PROGRAM or DATA sense byte as needed.

Nominal pulse: ~50 µs. With 5 V / 10 Ω the ideal current scale is ~0.5 A per card during the pulse.

## 7. Sense chain — validated topology and current V2 issue

The V1 topology worked end-to-end and should be preserved:

```text
10-turn sense coil
  one side -> SENSE_COMMON/GND
  other side -> SENSE_Dx

SENSE_Dx -> Schottky detector -> PEAK
PEAK -> 100nF -> GND
PEAK -> 10k -> GND
PEAK -> 47k -> 2N3904 base
2N3904 emitter -> GND
2N3904 collector -> DIG
DIG -> 10k -> +3V3
DIG -> 74HC165 input
```

Logic is inverted:

- no magnetic pulse -> transistor OFF -> DIG HIGH
- valid pulse -> transistor ON -> DIG LOW
- software therefore XORs the 16-bit HC165 raw value with `0xFFFF`.

### V1 validation numbers

With a PEAK flywire in V1:

- bypass core: ~0.013–0.014 V
- through core: ~1.65–1.67 V

### Latest V2 debug discovery — IMPORTANT

V2 replaced the earlier BAT54S implementation with discrete BAT85S. The assembled board initially produced no readable card data. After remembering to attach external 5 V, the original detector orientation drove PEAK toward 0 V rather than charging it. Reversing one BAT85S detector diode caused an immediate correct response:

- no effective core event: `PEAK ~0.010 V`
- inserted card / through-core event after reversing detector diode: `PEAK ~1.20–1.25 V`

Observed samples after the reversal included ~1.204, 1.244, 1.254, 1.248, 1.237, 1.242 V.

**Therefore the current assembled V2 has a Schottky detector polarity mismatch relative to the original schematic/footprint assumption.** One channel was experimentally fixed by physically reversing the diode. Before mass-reworking all 16 channels, verify a second known-through channel (for `0x48`, D6 and D3) in the same way. Once confirmed, update the canonical schematic/PCB symbol/footprint orientation so the error is not carried forward.

Do not infer polarity only from historical symbol drawings; use the empirically working orientation on the physical board as the source of truth and record whether the BAT85S banded cathode faces SENSE or PEAK.

## 8. 74HC165 chain — exact corrected pinout

This pinout was previously a source of confusion and is now fixed. For MC74HC165A-compatible devices:

- Pin 1 = `/PL` (Serial Shift / Parallel Load): LOW = parallel load, HIGH = shift
- Pin 2 = CLOCK
- Pins 3,4,5,6 = E,F,G,H
- Pin 7 = QH#
- Pin 8 = GND
- Pin 9 = QH
- Pin 10 = SA serial input
- Pins 11,12,13,14 = A,B,C,D
- Pin 15 = clock inhibit; tie GND
- Pin 16 = VCC

Both devices:

- GP17 -> Pin 1 `/PL`
- GP18 -> Pin 2 CLOCK
- Pin 15 -> GND
- Pin 16 -> 3V3, with 100 nF decoupling
- Pin 8 -> GND

Cascade:

```text
PROGRAM HC165 Pin10 SA -> GND
PROGRAM HC165 Pin9 QH -> DATA HC165 Pin10 SA
DATA HC165 Pin9 QH -> GP19
```

Desired channel mapping, no software bit reversal:

```text
D0_DIG -> A / pin11
D1_DIG -> B / pin12
D2_DIG -> C / pin13
D3_DIG -> D / pin14
D4_DIG -> E / pin3
D5_DIG -> F / pin4
D6_DIG -> G / pin5
D7_DIG -> H / pin6
```

With the current intended cascade and bit order, the expected decoded value is:

```python
core = raw ^ 0xFFFF
program = core & 0xFF
data = (core >> 8) & 0xFF
```

A healthy static chain with no sense pulse should read `RAW=FFFF`.

## 9. Rotary / MODE / LCD

### Rotary

8-position ladder uses **7 equal 10 kΩ resistors** between 3V3 and GND, creating 8 taps. Common -> GP28; 100 nF to GND.

Physical direction observed on the assembled board is reversed relative to the naïve ADC mapping. Software should use:

```python
position = (value * 7 + 32767) // 65535
position = 7 - position
```

Desired convention: counter-clockwise stop = BYTE0, clockwise stop = BYTE7.

### MODE button board

3-pin: `VCC`, `MODE/GP10`, `GND`.

- 10 kΩ pull-up VCC -> MODE
- 100 nF MODE -> GND
- tactile switch MODE -> GND
- red indicator LED below the button, wired so it lights while pressed:
  `VCC -> 1k -> LED -> MODE -> switch -> GND`

### LCD1602

4-bit parallel:

- RS GP11
- E GP12
- D4 GP13
- D5 GP14
- D6 GP15
- D7 GP16
- RW GND

## 10. New LED Panel — current hardware just connected

The old 5-wire Charlieplex board is replaced by a separate 2×74HC595 board.

### Mainboard interface

```text
Pin 1 +3V3
Pin 2 GND
Pin 3 LED_DATA  = GP27
Pin 4 LED_CLK   = GP26
Pin 5 LED_LATCH = GP22
```

### Intended cascade

```text
RP2040 GP27 DATA -> U1 SER (pin14)
U1 QH' (pin9)   -> U2 SER (pin14)
GP26 CLOCK       -> both pin11 SRCLK
GP22 LATCH       -> both pin12 RCLK
both pin10 /SRCLR -> +3V3
both pin13 /OE    -> GND
both pin16 VCC    -> +3V3
both pin8 GND     -> GND
100nF decoupling per 595
```

Standard 74HC595 outputs:

- Q0 pin15
- Q1 pin1
- Q2 pin2
- Q3 pin3
- Q4 pin4
- Q5 pin5
- Q6 pin6
- Q7 pin7

Intended visual mapping is `D7 ... D0` left-to-right and logical mapping `Q7 -> D7 ... Q0 -> D0`.

Intended roles:

- U1 = PROGRAM / IR, red LEDs
- U2 = DATA / ACC, green LEDs

Because U1 is nearest the MCU and shifts into U2, when writing two bytes the byte sent **first** ends up in U2. Therefore, under the intended mapping, software sends:

1. DATA / ACC byte
2. PROGRAM / IR byte
3. pulse LATCH

The new panel has **not yet been empirically verified**. The first Codex task should be to run `firmware/led_panel_test.py` without overwriting the production `main.py`, observe actual row/bit ordering, and adjust only software mapping unless a real board wiring fault is confirmed.

## 11. Future external RGB display link

GP20/GP21 are now intentionally freed for UART1:

```text
GP20 = UART1 TX -> external ESP32-S3 display controller RX
GP21 = UART1 RX <- external ESP32-S3 display controller TX
GND common
```

Future display target: 128×64 RGB HUB75/HUB75E, roughly 320×160 mm P2.5. It should have a separate 5 V high-current supply and its own ESP32/ESP32-S3 controller. Do not drive HUB75 directly from the CoreWeave RP2040.

## 12. Tiny RUN CPU — intended ISA

3-bit PC (`0..7`), 8-bit ACC, Z flag, optional C flag. Program Card is 8 instructions; Data Card is 8 bytes. RUN should physically fetch from the cards rather than preload everything into RAM, because the visible physical read is central to the exhibit.

| Machine code | Instruction | Meaning |
|---|---|---|
| 00 | NOP | no operation |
| 1n | LDA Dn | ACC <- DATA[n] |
| 2n | ADD Dn | ACC <- ACC + DATA[n] |
| 3n | SUB Dn | ACC <- ACC - DATA[n] |
| 4n | AND Dn | bitwise AND |
| 5n | OR Dn | bitwise OR |
| 6n | XOR Dn | bitwise XOR |
| 7n | CMP Dn | compare with DATA[n], ACC unchanged |
| 80 | OUT | OUT <- ACC |
| 9n | JMP n | unconditional branch |
| An | JZ n | branch if Z=1 |
| Bn | JNZ n | branch if Z=0 |
| C0 | SHL | shift left |
| D0 | SHR | shift right |
| E0 | ROL | circular rotate left |
| F0 | HALT | halt |

Keep the machine intentionally small: no stack, no CALL/RET, no general RAM for the first finished exhibit firmware.

Example add program:

```text
P0 10  LDA D0
P1 21  ADD D1
P2 80  OUT
P3 F0  HALT
```

Example LED-chase-style program:

```text
P0 10  LDA D0
P1 80  OUT
P2 E0  ROL
P3 91  JMP 1
```

## 13. Front-panel design state

Target panel is approximately **240 mm wide × ~60 mm high**. Design direction:

- all modules vertically centered
- LCD visible region: 70.8 × 23.8 mm
- MODE key cap: 10 × 10 mm
- MODE red indicator LED below button
- rotary module width: 29 mm; knob itself can be smaller than earlier render
- 3 mm LED lamps
- latest user-supplied logo is in `assets/060_9d1cafc2-7f7f-47b2-88d1-00cc04537cbb.png`
- latest front-panel render is in `assets/061_复古工业电子仪器产品渲染图.png`

Aesthetic: retro 1970s/classic computer peripheral, dark sloped front panel, green LCD, restrained industrial typography. Avoid a circular/radial logo that resembles Vault-Tec/Fallout too strongly.

## 14. Current debugging state and next actions

### Magnetic read

Known-good facts from the current assembled board:

- Card Detect works: PROGRAM inserted -> PDET active; removed -> inactive.
- Static HC165 chain reads `FFFF`.
- External 5 V and PROGRAM_COMMON are ~5 V; SENSE_COMMON ~0 V.
- CoreCard continuity checks passed for PROGRAM_COMMON->BYTE0 and SENSE_COMMON->SENSE_D6.
- BYTE0 was woven as `01001000` (`0x48`, D6 + D3 through-core).
- After physically reversing one BAT85S detector diode, the corresponding PEAK channel jumped from ~0.010 V baseline to ~1.20–1.25 V when the card was inserted/read.

So the primary unresolved magnetic task is to verify another known-through channel, then correct the detector polarity across the remaining affected channels and re-run the digital HC165 read. Once D6 and D3 are both fixed, BYTE0 should decode as `P=48` if byte ordering is as intended.

### New LED board

This is the immediate task. It has just been connected but not tested. Use `firmware/led_panel_test.py` with `mpremote ... run` first. Do not overwrite `main.py` until the real board ordering is confirmed.

Acceptance observations:

- PROGRAM/red row should walk D7 -> D0.
- DATA/green row should walk D7 -> D0.
- `PROGRAM=0xAA`, `DATA=0x55` should display alternating patterns in opposite phases.
- all 16 LEDs should illuminate during the all-on test.
- If rows are swapped, adjust byte send order or role mapping in software.
- If D0/D7 direction is reversed, adjust bit mapping in software.
- If only first 8 LEDs work, inspect U1 QH' pin9 -> U2 SER pin14.
- If none work, verify `/OE` pin13 low and `/SRCLR` pin10 high.

## 15. Files in this package

- `CODEX_START_HERE.md` — this canonical handoff.
- `PROMPT_FOR_CODEX.txt` — short instruction to paste into a new Codex session.
- `docs/PROJECT_STATUS.md` — concise current status and known-good/known-bad facts.
- `hardware/` — textual schematics, pin maps, connector map, ISA.
- `firmware/led_panel_test.py` — first test for newest 2×74HC595 board.
- `firmware/coreweave_final_charlieplex_reference.py` — last integrated firmware for the old Charlieplex LED board; use as the base for the final program, but replace its LED driver with the verified 74HC595 implementation.
- `firmware/magnetic_read_debug.py` — minimal drive + HC165 magnetic read diagnostic.
- `firmware/peak_debug.py` — ADC PEAK test using GP26 flywire; only use when GP26 is disconnected from the new LED panel or the LED panel is unplugged.
- `assets/` — materialized project schematics, photos, logo, and front-panel visual references that were available with downloadable backing bytes. Some historical images are superseded.
- `ASSET_MANIFEST.txt` — list of packaged files and notes.

## 16. Recommended Codex workflow

1. Read this file completely.
2. Inspect the latest mainboard and CoreCard SVGs in `assets/` as needed, but treat this file as canonical for corrected pinouts and polarity findings.
3. Detect the connected RP2040 using `mpremote connect list`.
4. Run `firmware/led_panel_test.py` temporarily using `mpremote ... run`, not `fs cp :main.py` yet.
5. Observe/ask for the actual LED behavior and patch the mapping if needed.
6. Once LED behavior is verified, refactor the LED write logic into a small module or into the integrated firmware.
7. Merge the new 74HC595 LED driver into the previous integrated firmware while keeping magnetic sensing quiet during reads.
8. Continue magnetic debug: validate a second reversed BAT85S channel, then rework/update remaining channels only after confirmation.
9. Re-run HC165 read for BYTE0=`0x48`; expected final decoded PROGRAM byte is `48`.
10. Only after both magnetic read and new LED panel are stable, restore and validate TEXT/HEX/BINARY/RUN end-to-end behavior.
