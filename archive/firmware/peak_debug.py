from machine import Pin, ADC
from time import sleep_ms, sleep_us

# PEAK-node ADC diagnostic.
# IMPORTANT: GP26 is used by the NEW LED Panel as CLOCK.
# Unplug/disable the new LED Panel before using this flywire test.
# Fly P_PEAKx -> GP26.

drive = Pin(0, Pin.OUT, value=0)
peak_adc = ADC(26)
PULSE_US = 50
SAMPLE_US = 100


def read_peak():
    drive.value(0)
    sleep_ms(20)
    baseline = peak_adc.read_u16()
    drive.value(1)
    sleep_us(PULSE_US)
    drive.value(0)
    sleep_us(SAMPLE_US)
    peak = peak_adc.read_u16()
    return baseline, peak, peak - baseline


print("CoreWeave P_PEAK DEBUG")
print("P_PEAK -> GP26; disconnect new LED panel first\n")

while True:
    base, peak, delta = read_peak()
    print("BASE={:5d}  PEAK={:5d}  DELTA={:+6d}  V={:.3f}".format(base, peak, delta, peak * 3.3 / 65535))
    sleep_ms(500)
