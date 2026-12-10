# Quick start / 使用与安装

## Controls / 操作

TEXT 自动读取两张卡。常态显示两行文字；顺时针选择 BYTE0→BYTE7，LCD 和 LED 对应选中地址。LCD 调试行包含 HEX / BIN，5秒不转动恢复文字。短按 MODE 切换 TEXT / RUN，并短暂显示模式和 ISA 2.0。

TEXT reads inserted cards automatically. Turn clockwise through bytes 0–7 to inspect hex and binary; after five seconds idle, plain text returns. Tap MODE to switch modes.

RUN 需要两卡插齐、初始扫描稳定后才能启动。取指和 LDA/LDB 操作数读取访问实体磁卡；步间隔约500 ms。长按 MODE 至少1秒重新运行。拔卡停止并清零，重新插齐后从头开始。旋钮不改变PC。

RUN waits for both cards and stable initial scans. It physically fetches each instruction and each load operand. Hold MODE for at least one second to restart. Removal stops and clears execution; reinsertion restarts. The knob does not change the program counter.

红排=IR，绿排=A；A中间值不等于有效数列输出。LCD中的O、外屏OUT才是最近一次OUT指令提交的值。HALT、END、ERROR停止；ERROR需检查程序/连接后重跑。

Red LEDs show IR; green LEDs show A. A may contain intermediate values. O/OUT is the last explicitly submitted output, which may differ from A after overflow.

## Install MicroPython application / 安装应用

目标板应已运行 RP2040 MicroPython；本仓库包含应用，不含 MicroPython UF2。记录的实测解释器为 MicroPython 1.29.0。不要对别的连接设备自动猜测端口。

The board must already run MicroPython. This repository provides the application, not an interpreter UF2. Confirm the correct device before copying files.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-tools.txt
mpremote connect list
```

将以下端口替换成实际枚举出的 Pico。先备份现有启动程序：

```sh
mkdir -p backups
mpremote connect /dev/ttyACM0 fs cp :main.py backups/main-before.py
```

首次部署且没有main.py时，备份命令会报文件不存在；只有确认新设备为空时才继续。`mpremote run` 为临时执行，Ctrl-C停止：

```sh
mpremote connect /dev/ttyACM0 run firmware/coreweave.py
```

持久安装并回读校验：

```sh
mpremote connect /dev/ttyACM0 fs cp firmware/coreweave.py :main.py
mpremote connect /dev/ttyACM0 fs cp :main.py backups/main-installed.py
python3 -c "from pathlib import Path; assert Path('firmware/coreweave.py').read_bytes() == Path('backups/main-installed.py').read_bytes()"
mpremote connect /dev/ttyACM0 reset
```

开机应出现 `CoreWeave ISA2.0`，随后进入TEXT。重新上电保留main.py。回滚时将备份复制为main.py并重启。

Program cards must use ISA 2.0 byte codes. Start with [LED chase](../examples/README.md), then Fibonacci. Host simulation does not replace testing physical magnetic reads.

## Display link / 外屏

GP20 TX→屏RX，GP21 RX←屏TX，GND共地；3.3V逻辑、115200 8N1。屏应答hello_ack后主板才发送frame，屏完成显示后应答frame_ack。屏需独立的合适电源，不能由UART引脚供电。

The optional display must implement [UART v2 / cw64-v1](UART_PROTOCOL_V2.md). It is a latest-state display, not a lossless output-history transport. A disconnected display does not block CPU execution.
