> HISTORICAL RECORD — may describe superseded hardware, ISA or deployment state. Start at ../../README.md.

# CoreWeave display protocol v1

UART1: 115200 baud, 8 data bits, no parity, 1 stop bit, 3.3V logic.
GP20 TX -> display controller RX; GP21 RX <- controller TX; shared GND.
The panel requires its own controller and suitable power supply; this is not HUB75 signaling.

UTF-8 JSON, one complete object per LF-terminated line. Each frame is a full snapshot.
The sender starts automatically, with no handshake. Changed state is sent at most
10 times/second; unchanged state is repeated every second. seq wraps at 2^32.
Unknown fields should be ignored. Drop unsupported versions or malformed frames.
Receiver should bound a line to 2048 bytes; on overflow discard through the next LF.
Show disconnected after 3000 ms without a valid frame. Reconnect on any valid frame.
No inbound commands are defined in v1.

Example:
```json
{"v":1,"type":"state","seq":123,"mode":"text","cards":{"p":true,"d":true},"p":[72,69,76,76,79,32,32,32],"d":[87,79,82,76,68,32,32,32],"sel":0,"led":[72,87],"cpu":{"state":"idle","pc":0,"ir":0,"acc":0,"out":0,"z":1,"c":0},"error":null}
```

- mode: text or run.
- cards.p/d: debounced card presence.
- p/d: eight byte values, or null when absent/not yet stable. Never interpret null as zeros.
- sel: rotary observation address 0..7. Does not change CPU execution.
- led: red PROGRAM/IR and green DATA/ACC bytes actually requested on the front panel.
- cpu.state: idle, waiting, running, halted, error.
- cpu.pc: next instruction address; when halted/error, address of that instruction.
- cpu.ir: last fetched instruction; acc/out: 8-bit registers; z/c: flags.
- error: null or BAD_INSTRUCTION.

Display suggestion for 64x64: text mode shows both eight-character ASCII strings,
selected address and two binary rows. Run mode emphasizes ACC plus PC, IR, OUT,
status and two binary rows. Layout belongs to the receiving controller.

Snapshot arrays are stabilized background readings. CPU fetches instructions and
operands directly from physical cards, so snapshots may lag those live reads.
