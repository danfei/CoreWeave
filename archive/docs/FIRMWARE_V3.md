> HISTORICAL RECORD — may describe superseded hardware, ISA or deployment state. Start at ../../README.md.

# CoreWeave two-mode firmware

Entry point: firmware/coreweave.py (single-file MicroPython program).

- Short MODE press/release: TEXT <-> RUN.
- Hold MODE >=1 second in RUN: reset and restart. Release does not switch mode.
- Hold in TEXT: no action.
- Rotary selects observation address only.
- TEXT continuously scans cards; two consecutive identical complete scans publish
  a new snapshot. Target scan interval is 100 ms, subject to device processing time.
- RUN waits for both cards and stable initial snapshots, then physically fetches
  instructions/operands every 500 ms. HALT retains results. Illegal encodings stop.
- Removal clears CPU and stops RUN; reinsertion starts from zero after stabilization.
- LED panel is blanked during each magnetic measurement, then restored.
- UART protocol is documented in UART_PROTOCOL_V1.md. No display acknowledgment needed.

Temporary execution (does not overwrite main.py):
```sh
mpremote connect /dev/ttyACM0 run firmware/coreweave.py
```
Only install as main.py after physical magnetic read and complete UI validation.
The old Charlieplex reference and original handoff remain unchanged.

Host tests:
```sh
python3 -m unittest discover -s tests -v
```
These validate controller logic with fake hardware; they cannot establish physical
BAT85S polarity, sense reliability, LCD appearance, or external display rendering.
The previously recorded second-channel diode verification and BYTE0=0x48 check
remain required. No magnetic circuit redesign has been made.

## Front-panel refinement

Physical feedback supersedes the old handoff rotary direction: ADC position is now
used without inversion, for clockwise BYTE0 -> BYTE7 on this assembled device.
Rotary changes require 40 ms stability. TEXT normally shows only the two card
strings, without prefixes. Turning selects address/LED bytes and shows address,
hex value and eight binary digits (e.g. P0:48 01001000) for 5 seconds after the last stable position change.
Short MODE displays TEXT MODE / RUN MODE for 700 ms without blocking scans or UART.
