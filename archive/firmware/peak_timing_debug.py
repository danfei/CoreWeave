from machine import Pin, ADC
from time import sleep_ms, sleep_us

# Multi-time-point PEAK diagnostic. Disconnect new LED Panel first.
drive = Pin(0, Pin.OUT, value=0)
peak = ADC(26)


def volts(x):
    return x * 3.3 / 65535


while True:
    drive.value(0)
    sleep_ms(20)
    v0 = peak.read_u16()
    drive.value(1)
    sleep_us(10)
    v1 = peak.read_u16()
    sleep_us(40)
    v2 = peak.read_u16()
    drive.value(0)
    v3 = peak.read_u16()
    sleep_us(10)
    v4 = peak.read_u16()
    sleep_us(100)
    v5 = peak.read_u16()
    print("BASE {:.3f} | ON10 {:.3f} | ON50 {:.3f} | OFF0 {:.3f} | OFF10 {:.3f} | OFF100 {:.3f}".format(
        volts(v0), volts(v1), volts(v2), volts(v3), volts(v4), volts(v5)))
    sleep_ms(500)
