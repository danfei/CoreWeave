# Hardware / 硬件资料

## Current interface

- RP2040/Pico + MicroPython; 2 passive cards, 8 bytes each.
- GP0–7: BYTE0–7 MOSFET gates; GP8/9: active-low PROGRAM/DATA card detect.
- GP10: MODE; GP11–16: LCD1602; GP17–19: 74HC165 sense chain.
- GP20/21: UART1 TX/RX; GP22/26/27: 74HC595 latch/clock/data; GP28: rotary ADC.
- Rotary mapping has **no software inversion** on the validated board: clockwise 0→7.
- Red LED row=IR in RUN, green=A; TEXT rows display the selected card bytes.

Files: [pin map](MAINBOARD_PINMAP.csv), [card connector](CORECARD_CONNECTOR.csv), [LED panel wiring](LED_PANEL_V3_SCHEMATIC.txt), [ISA 2.0 codes](INSTRUCTION_SET.csv).

Both cards share low-side BYTE drive lines. Sense values are decoded from the inverted 16-bit shift chain: PROGRAM=low byte, DATA=high byte. The eight cores are D7→D0 visually.

## Read before building / 制作前必读

`reference/` contains historical schematic SVG exports from September. They are not confirmed to match the final working hardware. In particular, the power rail, sense detector polarity, diode rework, LED architecture and rotary direction changed during development. The latest October 25 schematic files and final PCB/BOM sources are absent from this package.

历史记录中出现过5V驱动、3.3V实验、二极管方向修正及双卡串扰调查。请勿把它们拼成一个未经验证的新电路；实际装配和最终原理图需逐项核对。USB可让主控运行，但并不自动证明磁驱动电源正常。

The cards remain passive/read-only. Writing a card means rewiring its address paths; no programming voltage or flash command writes the card. See [status](../docs/STATUS.md) and the archived [drive-topology review](../archive/docs/DRIVE_TOPOLOGY_REVIEW_2026-10-25.md) for investigation limits.
