# ISA 2.0 card recipes / 穿卡程序

All byte strings below are hexadecimal, in physical address order 0–7. Output sequences are decimal unless marked HEX. DATA bytes not specified are 00. Both cards must be inserted in RUN, even if the program does not load DATA.

| Demo / 示例 | PROGRAM[0..7] | DATA | Expected OUT / 预期输出 |
|---|---|---|---|
| LED chase / 流水灯 | `40 02 36 61 00 00 00 00` | D0=01 | HEX 01,02,04,08,10,20,40,80,01… |
| Blink / 闪烁 | `10 02 33 61 00 00 00 00` | all 00 | 0,255,0,255… |
| Fibonacci / 斐波那契 | `40 02 14 20 96 61 00 00` | D0=01 | 1,1,2,3,5,8,13,21,34,55,89,144,233; HALT |
| Triangular / 三角数 | `40 13 02 24 20 62 00 00` | D0=01 | 1,3,6,10… modulo 256 |
| Countdown / 倒计时 | `40 02 75 23 61 00 00 00` | D0=05 | 5,4,3,2,1,0; HALT |
| Maximum / 较大值 | `40 51 26 C5 66 12 02 00` | D0=03, D1=05 | 5; HALT |

Machine-readable recipes: [programs.json](programs.json). The independent simulator is the validation source.

## TEXT: DO NOT / PANIC

PROGRAM: `44 4F 20 4E 4F 54 20 20`<br>
DATA: `50 41 4E 49 43 20 20 20`

Text padding uses ASCII space 20, not 00. A character's eight binary digits correspond to D7–D0; e.g. D=44=01000100, so thread D6 and D2.

## Fibonacci in eight bytes / 八字节详解

1. P0 `LDA 0`: A=1; reset has already made B=0.
2. P1 `OUT A`: submit the current term.
3. P2 `SWAP`: exchange A/B.
4. P3 `ADD`: A=A+B, the next term.
5. P4 `JC 6`: if the sum exceeded 255, stop at P6 before publishing it.
6. P5 `JMP 1`: otherwise output and repeat.
7. P6 `HALT`; unused P7 also contains 00.

例如(A,B)=(2,1)，交换为(1,2)，相加得到(3,2)，随后输出3。下一项377超出8位，A回绕为121、C=1，JC使程序在OUT前停下，所以最后OUT仍是233。

Two consecutive 1s are distinct output events. Red/green LEDs show IR/A, so SWAP and arithmetic can visibly change A between outputs; use OUT for the sequence itself.
