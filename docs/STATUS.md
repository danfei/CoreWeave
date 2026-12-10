# Project status / 当前状态

整理日期 / Prepared: 2026-12-10. This is the current entry point; archive notes preserve older observations.

## Software

- Current firmware: ISA 2.0, TEXT/RUN, two 8-bit registers A/B, independent comparison result, carry/no-borrow flag, explicit OUT events.
- 104 legal opcodes / 152 illegal opcodes. No implicit wrap from P7 to P0; a non-branch at P7 completes then enters END. HALT=00.
- Atomic CPU commit on detected read failure; numeric 00 is valid data. Stable electrical misreads cannot all be detected by software.
- UART v2 handshake, profile cw64-v1; frames include A/B/C/CMP, run ID and OUT sequence. Latest-state policy may skip intermediate outputs during disconnection or congestion.
- Physical read timing retained from the deployed baseline: 5 ms settle, 50 μs drive, 100 μs post-pulse delay. These are software delay parameters, not oscilloscope measurements.

## Recorded deployment

The saved deployment record is dated 2026-12-07. The production firmware was copied to main.py, read back byte-for-byte, and soft-rebooted. The ISA 2.0 startup banner appeared; eight seconds of observation showed no traceback. Old firmware was retained on the board as main_v1_backup.py and in the original local workspace.

An on-board MicroPython test fed program/data bytes from RAM to the production CPU class. It produced Fibonacci 1,1,...233 and halted with A=121, B=233, OUT=233. This proves interpreter execution of that test, not magnetic-card correctness.

During that check both card-detect inputs reported no cards, and the external screen had not completed the handshake. No power-cycle or physical V2 card acceptance was recorded. 本次资料整理不连接或修改设备。

## Remaining hardware work

1. Insert ISA 2.0 LED-chase and Fibonacci cards; compare actual bytes and outputs with the examples.
2. Validate restart, card removal/reinsertion, LCD status and real LED output.
3. Complete the external display handshake and rendering test.
4. Reconcile final hardware changes with editable schematics and PCB production files.

Earlier dual-card crosstalk investigations, diode changes and 3.3 V experiments are historical records. The user later reported the device working normally, but the final hardware rework is not fully documented here. Do not infer a verified production circuit or one proven root cause from those experiments.

## Available hardware sources

This preparation contains September schematic SVG references, connector/pin maps and LED-panel notes. The October 25 Demo/Mainboard/CoreCard SVGs mentioned earlier were on removable storage and were not available in the paths searched during this preparation. Editable PCB projects, Gerbers and an authoritative final BOM are not included.
