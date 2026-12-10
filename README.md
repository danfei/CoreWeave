# CoreWeave / 织码

**把代码穿进磁环，让计算过程看得见。**<br>
**Thread your code. See computation happen.**

CoreWeave 是一台用实体穿线磁卡输入文字和程序的交互式计算装置。它借用阿波罗时代磁芯绳存储器的思想，以 RP2040 / MicroPython 读取磁卡，在 LCD、两排 LED 和可选的 64×64 外屏上展示计算。

CoreWeave is a hands-on computer exhibit inspired by core-rope memory. Physically wired cards store characters or instructions; an RP2040 reads them and makes computation visible. It is an educational reinterpretation, not a replica of the Apollo computer.

## Start here / 从这里开始

| 内容 / Content | 入口 / Link |
|---|---|
| 使用与安装 / Operation & installation | [Quick start](docs/QUICK_START.md) |
| 实现和验证范围 / Implementation & validation | [Project status](docs/STATUS.md) |
| 定稿指令集 / Frozen ISA 2.0 | [Specification](docs/ISA_V2_SPEC.md) · [CSV](hardware/INSTRUCTION_SET.csv) |
| 六个8字节程序 / Six 8-byte programs | [Examples](examples/README.md) · [JSON](examples/programs.json) |
| 硬件与引脚 / Hardware & pinout | [Hardware notes](hardware/README.md) |
| 外屏握手 / External display handshake | [UART protocol v2](docs/UART_PROTOCOL_V2.md) |
| Maker Faire 中英三折页 / Bilingual brochure | [PDF](media/brochure/CoreWeave_MakerFaire_Retro_Bilingual.pdf) · [Build source](media/brochure/) |
| 项目整理清单 / Publication checklist | [Release preparation](docs/RELEASE_PREPARATION.md) |

## How it works / 工作原理

每卡有 BYTE0–BYTE7 八条地址线、D7–D0 八个数据位。地址线穿过某位磁环表示 1，绕过表示 0。读取时发送短电流脉冲，感应电路捕获磁通变化，74HC165 将两个卡槽的读数串行送给主控。数据保存在导线路径里，断电不丢失；修改数据需要重新穿线。

Each card stores eight bytes. A wire passing through a bit's core encodes 1; bypassing it encodes 0. A current pulse and sense circuitry recover the byte. The cards are passive and read-only; computation happens in the microcontroller, not in the card.

- **TEXT / 文字模式**：插卡自动读取；旋钮选择字节，显示 HEX 与八位二进制，停转5秒恢复文字。
- **RUN / 编程模式**：从实体卡取指；双8位寄存器 A/B，8条程序空间，8字节只读数据。红灯显示 IR，绿灯显示 A。
- **MODE**：短按切换；RUN 中长按约1秒清零重跑。
- **Display**：UART1 GP20 TX / GP21 RX，115200 8N1，主动握手后才发送画面。

In TEXT, insert cards to read automatically; turn the knob to inspect bytes and wait five seconds to return to text. Tap MODE to switch modes. In RUN, hold MODE for about one second to restart. Both cards must be present, including for register-only programs.

## Firmware and ISA / 固件与版本

Production entry: [`firmware/coreweave.py`](firmware/coreweave.py), installed as `main.py` on the Pico.

**ISA 2.0 is incompatible with V1.** `00` is now HALT, `02` is OUT A, `40..47` is LDA. Re-encode V1 program cards. ISA 2.0 (instruction set) and UART protocol v2 (display transport) are separate version numbers.

The V2 firmware has been installed and read back successfully on the project board. Host tests and an on-device, memory-fed Fibonacci test passed. Physical V2 program-card tests and an acknowledged external-screen session remain unverified in the recorded deployment. See [status](docs/STATUS.md) for precise limits.

## Try the simulator / 无需硬件先体验

Python 3.10+; simulator and host tests use the standard library only.

```sh
python3 simulator/isa_v2.py
python3 -m unittest discover -s tests -p 'test_firmware.py' -v
python3 tests/test_isa_v2_final.py
```

The last command runs the exhaustive ISA audit and refreshes its JSON report. For hardware installation, follow [the quick start](docs/QUICK_START.md); connecting a debugger can interrupt the running device.

## Repository layout / 目录

```text
firmware/       current single-file MicroPython firmware
simulator/      independent ISA model and validation records
tests/          firmware regression and ISA audit
examples/       physical-card byte recipes
hardware/       current pin maps; explicitly historical schematic references
docs/           operation, protocol, specification, status
media/brochure/  latest bilingual PDF and editable generator
archive/        historical firmware and design/debug notes; not installation targets
```

## Project and community / 项目与社区

Project repository: [danfei/CoreWeave](https://github.com/danfei/CoreWeave). Community: [SZDIY](https://szdiy.org/).

Released under the [MIT License](LICENSE), copyright (c) 2026 danfei. See [rights notes](RIGHTS.md) for third-party materials. Historical schematic files are reference exports, not a manufacturing release.
