from machine import Pin
from time import sleep_ms, sleep_us

# CoreWeave newest LED Panel test
# 2 x 74HC595
# GP27 DATA, GP26 CLOCK, GP22 LATCH

DATA_PIN = 27
CLOCK_PIN = 26
LATCH_PIN = 22

data_pin = Pin(DATA_PIN, Pin.OUT, value=0)
clock_pin = Pin(CLOCK_PIN, Pin.OUT, value=0)
latch_pin = Pin(LATCH_PIN, Pin.OUT, value=0)


def clock_pulse():
    clock_pin.value(1)
    sleep_us(2)
    clock_pin.value(0)
    sleep_us(2)


def latch_pulse():
    latch_pin.value(1)
    sleep_us(2)
    latch_pin.value(0)
    sleep_us(2)


def shift_byte(value):
    # Intended mapping: Q7->D7 ... Q0->D0; shift MSB first.
    for bit in range(7, -1, -1):
        data_pin.value((value >> bit) & 1)
        clock_pulse()


def write_leds(program, data):
    # U1 nearest MCU is intended PROGRAM, U2 is DATA.
    # First shifted byte migrates to U2, so send DATA first.
    latch_pin.value(0)
    shift_byte(data)
    shift_byte(program)
    latch_pulse()


def all_off():
    write_leds(0x00, 0x00)


def all_on():
    write_leds(0xFF, 0xFF)


print("\n==============================")
print("CoreWeave LED Panel V3 Test")
print("==============================\n")

all_off()
sleep_ms(1000)

print("TEST 1: PROGRAM / RED, D7 -> D0")
for bit in range(7, -1, -1):
    value = 1 << bit
    print("PROGRAM {:08b}".format(value))
    write_leds(value, 0x00)
    sleep_ms(500)
all_off()
sleep_ms(800)

print("TEST 2: DATA / GREEN, D7 -> D0")
for bit in range(7, -1, -1):
    value = 1 << bit
    print("DATA    {:08b}".format(value))
    write_leds(0x00, value)
    sleep_ms(500)
all_off()
sleep_ms(800)

print("TEST 3: AA / 55")
for _ in range(6):
    write_leds(0xAA, 0x55)
    sleep_ms(500)
    write_leds(0x55, 0xAA)
    sleep_ms(500)
all_off()
sleep_ms(800)

print("TEST 4: ALL LED")
for _ in range(3):
    all_on()
    sleep_ms(500)
    all_off()
    sleep_ms(500)

print("TEST 5: COUNTER; CTRL-C to stop")
value = 0
while True:
    program = value
    data = value ^ 0xFF
    write_leds(program, data)
    print("P={:02X} {:08b}   D={:02X} {:08b}".format(program, program, data, data))
    value = (value + 1) & 0xFF
    sleep_ms(100)
