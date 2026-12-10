# CoreWeave → 64×64 LED：协议 v2 / cw64-v1

UART1 115200 8N1，3.3V，共地。主板GP20 TX接屏RX，GP21 RX接屏TX。
每消息为UTF-8单行JSON，以LF (0x0A)结束。忽略空行；单行最长2048字节。
主板为发起方。此协议替代v1默认直接发送状态的行为。

## 握手

主板上电/重连后每秒发送hello，未收到匹配应答绝不发送frame：
```json
{"v":2,"type":"hello","session":"cw-example-1","device":"CoreWeave","profile":"cw64-v1","width":64,"height":64}
```
屏端初始化完成后应答，session必须原样回传：
```json
{"v":2,"type":"hello_ack","session":"cw-example-1","device":"LED64","profile":"cw64-v1","width":64,"height":64}
```
主板验证v、type、session、profile、width、height。device仅用于说明。
每次新握手session都会变化。屏端遇到新的有效hello应切换会话并应答。

## 显示帧

以下示例实际传输为一行：
```json
{"v":2,"type":"frame","session":"cw-example-1","seq":0,"mode":"text","view":"normal","clear":true,"font":"6x8","bg":"000000","items":[{"x":2,"y":0,"color":"808080","text":"TEXT"},{"x":2,"y":12,"color":"FF4040","text":"PROGRAM"},{"x":2,"y":22,"color":"FFFFFF","text":"HELLO..."},{"x":2,"y":38,"color":"40FF60","text":"DATA"},{"x":2,"y":48,"color":"FFFFFF","text":"PP......"}]}
```
- 坐标为左上角像素坐标，文本y是字符格顶部，不是字体基线。
- font=6x8表示每字符格宽6高8，建议5x7字形加间距。ASCII文本不自动换行。
- color/bg为RRGGBB字符串，无#。屏端自行处理实际面板亮度/颜色映射。
- clear=true表示完整新画面：清空离屏缓冲、绘制全部items，再一次性刷新。
- mode=text/run；view=normal/debug/banner。
- 非可打印字节显示点号。缺卡NO CARD，等待稳定READING。
- debug页：y=0 TEXT A地址；y=12 P xx 字符；y=22 八位二进制；y=38 D xx 字符；y=48 八位二进制。
- RUN页：y=0 RUN/HALT/WAIT/ERROR；y=11当前展示指令的PC和IR；y=22助记符；y=34 ACC；y=45 OUT；y=56 Z/C。
- 切模式700ms内发送banner页，文字模式停转5秒后退出debug。

显示完成后应答：
```json
{"v":2,"type":"frame_ack","session":"cw-example-1","seq":0}
```
必须匹配会话和序号。seq从0开始，32位回绕。不要只回hello_ack而不回frame_ack。

## 节奏与错误恢复

- 主板同一时间只有一帧等待应答；其间变化合并为最新画面。
- 内容变化最高10Hz；无变化每秒发完整帧，序号递增，兼作心跳。
- 从主板写完一帧起，1秒未收到匹配frame_ack，建立新session重新握手。
- 串口发送卡住1秒也重新握手，先发送LF供接收端重新定位行边界。
- 屏端3秒未收到有效frame，显示NO LINK；继续响应hello以恢复。
- 空行、损坏JSON、旧session忽略。超长行丢弃至下一个LF，随后恢复解析。
- 不支持的版本/profile/尺寸不要回复成功应答。

## 屏端处理伪代码

收到hello且版本/格式/尺寸受支持：保存session，回复hello_ack。
收到匹配session的frame：校验字段、离屏绘制、刷新，回复frame_ack。
持续监测最后有效frame时间，超过3秒显示NO LINK。

主板CPU、磁卡、LCD和按钮不等待屏端；没有连接时主板照常运行。


## ISA 2.0 firmware extension (2026-12-07)

Handshake profile remains cw64-v1; hello adds `isa: "2.0"` and `output_policy: "latest"`.
Frames retain the same items renderer and add `cpu` and `output_policy: "latest"`.
`cpu` contains isa, state, pc (next or stop address), executed_pc, ir, a, b, out, c,
cmp (null/LT/EQ/GT), run_id, out_seq, last_output, error.
States: idle/waiting/running/halted/end/error. last_output is null until an OUT,
then {run_id,seq,value,source,pc}. Equal consecutive values have different seq.
run_id combines an 8-byte boot random ID with a reset counter. The output counter
uses MicroPython arbitrary precision integers. UART reconnect does not reset CPU.

This is a latest-state display, NOT a lossless event stream. CPU never waits for
UART ACK. A receiver showing history must compare (run_id,out_seq), deduplicate
repeated snapshots, reset on changed run_id, and mark skipped sequence numbers as
missing outputs. Reconnection does not replay missed events. The items display
shows latest OUT in decimal, A/B and IR in hex, and C/CMP. Legacy renderers may
ignore new metadata while still drawing the supplied items.
