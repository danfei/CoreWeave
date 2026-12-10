from machine import Pin, ADC
from time import sleep_ms, sleep_us

# Minimal CoreWeave V2 magnetic read debug.
# LED outputs deliberately disabled / unused.

drives = [Pin(i, Pin.OUT, value=0) for i in range(8)]
p_detect = Pin(8, Pin.IN, Pin.PULL_UP)
d_detect = Pin(9, Pin.IN, Pin.PULL_UP)
pl = Pin(17, Pin.OUT, value=1)
clk = Pin(18, Pin.OUT, value=0)
data = Pin(19, Pin.IN)
rotary = ADC(28)

# Put the old Charlieplex pins in Hi-Z if present.
for pin_no in [20, 21, 22, 26, 27]:
    Pin(pin_no, Pin.IN)

PULSE_US = 50
SETTLE_US = 100
DISCHARGE_MS = 10


def all_off():
    for p in drives:
        p.value(0)


def read_rotary():
    adc = rotary.read_u16()
    pos = (adc * 7 + 32767) // 65535
    pos = max(0, min(7, pos))
    pos = 7 - pos
    return pos, adc


def read_hc165():
    pl.value(0)
    sleep_us(5)
    pl.value(1)
    sleep_us(5)
    value = 0
    for _ in range(16):
        value = (value << 1) | data.value()
        clk.value(1)
        sleep_us(3)
        clk.value(0)
        sleep_us(3)
    return value


def decode(raw):
    core = raw ^ 0xFFFF
    program = core & 0xFF
    data_byte = (core >> 8) & 0xFF
    return core, program, data_byte


def read_address(address):
    all_off()
    sleep_ms(DISCHARGE_MS)
    raw_before = read_hc165()
    drives[address].value(1)
    sleep_us(PULSE_US)
    drives[address].value(0)
    sleep_us(SETTLE_US)
    raw_after = read_hc165()
    core, p, d = decode(raw_after)
    return raw_before, raw_after, core, p, d


print("\n========================================")
print(" COREWEAVE V2 MAGNETIC READ DEBUG")
print("========================================\n")
all_off()

while True:
    addr, adc = read_rotary()
    before, after, core, p, d = read_address(addr)
    print("ADDR={} PDET={} DDET={}".format(addr, 0 if p_detect.value() else 1, 0 if d_detect.value() else 1))
    print("STATIC {:04X}  {:016b}".format(before, before))
    print("PULSE  {:04X}  {:016b}".format(after, after))
    print("CORE   {:04X}  P={:02X} D={:02X}".format(core, p, d))
    print("P BIN  {:08b}".format(p))
    print("D BIN  {:08b}".format(d))
    print("----------------------------------------")
    sleep_ms(500)
