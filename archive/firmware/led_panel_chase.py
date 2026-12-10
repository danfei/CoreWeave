from machine import Pin
from time import sleep_ms, sleep_us

# Temporary 2x74HC595 chase: intended red row, then green row.
data = Pin(27, Pin.OUT, value=0)
clock = Pin(26, Pin.OUT, value=0)
latch = Pin(22, Pin.OUT, value=0)


def write_leds(program, data_byte):
    latch.value(0)
    for value in (data_byte, program):
        for bit in range(7, -1, -1):
            data.value((value >> bit) & 1)
            clock.value(1)
            sleep_us(2)
            clock.value(0)
            sleep_us(2)
    latch.value(1)
    sleep_us(2)
    latch.value(0)


try:
    while True:
        for row in range(2):
            for bit in range(7, -1, -1):
                value = 1 << bit
                write_leds(value if row == 0 else 0,
                           value if row == 1 else 0)
                sleep_ms(300)
finally:
    write_leds(0, 0)
