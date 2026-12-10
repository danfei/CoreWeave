from machine import Pin, ADC
from time import sleep_ms, sleep_us, ticks_ms, ticks_diff

# ============================================================
# CoreWeave V2 integrated reference firmware
# OLD Charlieplex LED Panel version.
# Keep as the integration baseline; replace LED driver with the
# verified 2x74HC595 driver after new panel testing.
# ============================================================

DEBUG = True
DRIVE_PINS = list(range(8))
PROGRAM_DETECT_PIN = 8
DATA_DETECT_PIN = 9
MODE_BUTTON_PIN = 10
LCD_RS, LCD_E = 11, 12
LCD_D4, LCD_D5, LCD_D6, LCD_D7 = 13, 14, 15, 16
HC_LOAD, HC_CLOCK, HC_DATA = 17, 18, 19
LED_GPIO = [20, 21, 22, 26, 27]
ROTARY_ADC = 28

PULSE_US = 50
SENSE_SETTLE_US = 100
DISCHARGE_MS = 5
BUTTON_DEBOUNCE_MS = 180
RUN_STEP_MS = 450
RUN_OUT_STEP_MS = 700

drives = [Pin(n, Pin.OUT, value=0) for n in DRIVE_PINS]
program_detect = Pin(PROGRAM_DETECT_PIN, Pin.IN, Pin.PULL_UP)
data_detect = Pin(DATA_DETECT_PIN, Pin.IN, Pin.PULL_UP)
mode_button = Pin(MODE_BUTTON_PIN, Pin.IN, Pin.PULL_UP)
hc_load = Pin(HC_LOAD, Pin.OUT, value=1)
hc_clock = Pin(HC_CLOCK, Pin.OUT, value=0)
hc_data = Pin(HC_DATA, Pin.IN)
rotary = ADC(ROTARY_ADC)

lcd_rs = Pin(LCD_RS, Pin.OUT)
lcd_e = Pin(LCD_E, Pin.OUT)
lcd_d4 = Pin(LCD_D4, Pin.OUT)
lcd_d5 = Pin(LCD_D5, Pin.OUT)
lcd_d6 = Pin(LCD_D6, Pin.OUT)
lcd_d7 = Pin(LCD_D7, Pin.OUT)


def lcd_pulse():
    lcd_e.value(1); sleep_us(2); lcd_e.value(0); sleep_us(50)


def lcd_write4(value):
    lcd_d4.value((value >> 0) & 1)
    lcd_d5.value((value >> 1) & 1)
    lcd_d6.value((value >> 2) & 1)
    lcd_d7.value((value >> 3) & 1)
    lcd_pulse()


def lcd_send(value, rs):
    lcd_rs.value(rs)
    lcd_write4((value >> 4) & 0x0F)
    lcd_write4(value & 0x0F)


def lcd_cmd(value):
    lcd_send(value, 0)
    if value == 0x01:
        sleep_ms(2)


def lcd_char(char):
    lcd_send(ord(char), 1)


def lcd_init():
    sleep_ms(50)
    lcd_rs.value(0); lcd_e.value(0)
    lcd_write4(0x03); sleep_ms(5)
    lcd_write4(0x03); sleep_us(150)
    lcd_write4(0x03); lcd_write4(0x02)
    lcd_cmd(0x28); lcd_cmd(0x0C); lcd_cmd(0x06); lcd_cmd(0x01)


def lcd_goto(row, col):
    address = col if row == 0 else 0x40 + col
    lcd_cmd(0x80 | address)


def lcd_line(row, text):
    text = str(text)[:16]
    text += " " * (16 - len(text))
    lcd_goto(row, 0)
    for char in text:
        lcd_char(char)


def all_drives_off():
    for drive in drives:
        drive.value(0)


# OLD Charlieplex panel definitions.
led_pins = [Pin(n, Pin.IN) for n in LED_GPIO]
LED_PAIRS = [
    (0,1),(1,0),(0,2),(2,0),(0,3),(3,0),(0,4),(4,0),
    (1,2),(2,1),(1,3),(3,1),(1,4),(4,1),(2,3),(3,2)
]
led_state = [False] * 16
led_cursor = 0


def leds_off():
    for pin in led_pins:
        pin.init(Pin.IN)


def clear_led_state():
    for i in range(16):
        led_state[i] = False


def set_led_bytes(program_byte, data_byte):
    for i in range(8):
        bit = 7 - i
        led_state[i] = bool(program_byte & (1 << bit))
        led_state[8+i] = bool(data_byte & (1 << bit))


def led_refresh_once():
    global led_cursor
    leds_off()
    for _ in range(16):
        index = led_cursor
        led_cursor = (led_cursor + 1) % 16
        if led_state[index]:
            anode, cathode = LED_PAIRS[index]
            led_pins[cathode].init(Pin.OUT, value=0)
            led_pins[anode].init(Pin.OUT, value=1)
            return


def program_present(): return program_detect.value() == 0

def data_present(): return data_detect.value() == 0


def read_rotary():
    adc = rotary.read_u16()
    position = (adc * 7 + 32767) // 65535
    position = max(0, min(7, position))
    position = 7 - position
    return position, adc


def read_hc165():
    hc_load.value(0); sleep_us(3)
    hc_load.value(1); sleep_us(3)
    value = 0
    for _ in range(16):
        value = (value << 1) | hc_data.value()
        hc_clock.value(1); sleep_us(2)
        hc_clock.value(0); sleep_us(2)
    return value


def decode_raw(raw):
    core = raw ^ 0xFFFF
    return core & 0xFF, (core >> 8) & 0xFF


def read_address(address):
    leds_off()
    all_drives_off()
    sleep_ms(DISCHARGE_MS)
    drives[address].value(1)
    sleep_us(PULSE_US)
    drives[address].value(0)
    sleep_us(SENSE_SETTLE_US)
    raw = read_hc165()
    program, data = decode_raw(raw)
    if DEBUG:
        print("READ", address, "RAW={:04X}".format(raw), "P={:02X}".format(program), "D={:02X}".format(data))
    return program, data


def scan_cards():
    p_card, d_card = [0]*8, [0]*8
    for address in range(8):
        p, d = read_address(address)
        p_card[address], d_card[address] = p, d
    return p_card, d_card


def safe_ascii(value):
    return chr(value) if 32 <= value <= 126 else "."


def card_text(card):
    return "".join(safe_ascii(v) for v in card)


def card_hex(card):
    return "".join("{:02X}".format(v) for v in card)


MODE_TEXT, MODE_HEX, MODE_BINARY, MODE_RUN = 0, 1, 2, 3
MODE_COUNT = 4
mode = MODE_TEXT
program_card, data_card = [0]*8, [0]*8
cache_valid = False


def display_text():
    lcd_line(0, "P:" + card_text(program_card))
    lcd_line(1, "D:" + card_text(data_card))


def display_hex():
    lcd_line(0, card_hex(program_card))
    lcd_line(1, card_hex(data_card))


def display_binary():
    index, _ = read_rotary()
    p, d = program_card[index], data_card[index]
    lcd_line(0, "P{} {:08b}".format(index, p))
    lcd_line(1, "D{} {:08b}".format(index, d))


def update_normal_leds():
    index, _ = read_rotary()
    set_led_bytes(program_card[index], data_card[index])


# Tiny CPU
pc = acc = out_reg = flag_z = flag_c = current_ir = 0
run_halted = False
run_error = None
last_run_step = 0


def update_zero_flag():
    global flag_z
    flag_z = 1 if acc == 0 else 0


def instruction_name(ir):
    opcode, operand = ir >> 4, ir & 0x0F
    names = ["NOP","LDA","ADD","SUB","AND","OR","XOR","CMP","OUT","JMP","JZ","JNZ","SHL","SHR","ROL","HALT"]
    name = names[opcode]
    if opcode in (1,2,3,4,5,6,7): return "{} D{}".format(name, operand)
    if opcode in (9,10,11): return "{} {}".format(name, operand)
    return name


def operand_valid(opcode, operand):
    return operand <= 7 if opcode in (1,2,3,4,5,6,7,9,10,11) else True


def read_data(address):
    _, d = read_address(address)
    return d


def reset_cpu():
    global pc, acc, out_reg, flag_z, flag_c, current_ir, run_halted, run_error, last_run_step
    pc = acc = out_reg = current_ir = flag_c = 0
    flag_z = 1
    run_halted = False
    run_error = None
    last_run_step = ticks_ms()
    set_led_bytes(0, 0)


def show_run_state(executed_pc, ir):
    lcd_line(0, "P{} {:02X} {}".format(executed_pc, ir, instruction_name(ir)))
    lcd_line(1, "A:{:02X} O:{:02X} Z{}C{}".format(acc, out_reg, flag_z, flag_c))
    set_led_bytes(ir, acc)


def cpu_step():
    global pc, acc, out_reg, flag_z, flag_c, current_ir, run_halted, run_error
    executed_pc = pc
    current_ir, _ = read_address(pc)  # actual physical PROGRAM fetch
    opcode, operand = current_ir >> 4, current_ir & 0x0F
    if not operand_valid(opcode, operand):
        run_halted = True
        run_error = "BAD ARG {:02X}".format(current_ir)
        return
    next_pc = (pc + 1) & 0x07
    if opcode == 0x0:
        pass
    elif opcode == 0x1:
        acc = read_data(operand); update_zero_flag()
    elif opcode == 0x2:
        value = read_data(operand); result = acc + value
        flag_c = 1 if result > 0xFF else 0; acc = result & 0xFF; update_zero_flag()
    elif opcode == 0x3:
        value = read_data(operand); flag_c = 1 if acc >= value else 0
        acc = (acc - value) & 0xFF; update_zero_flag()
    elif opcode == 0x4:
        acc &= read_data(operand); update_zero_flag()
    elif opcode == 0x5:
        acc = (acc | read_data(operand)) & 0xFF; update_zero_flag()
    elif opcode == 0x6:
        acc = (acc ^ read_data(operand)) & 0xFF; update_zero_flag()
    elif opcode == 0x7:
        value = read_data(operand); flag_z = 1 if acc == value else 0; flag_c = 1 if acc >= value else 0
    elif opcode == 0x8:
        out_reg = acc
    elif opcode == 0x9:
        next_pc = operand
    elif opcode == 0xA:
        if flag_z: next_pc = operand
    elif opcode == 0xB:
        if not flag_z: next_pc = operand
    elif opcode == 0xC:
        flag_c = 1 if (acc & 0x80) else 0; acc = (acc << 1) & 0xFF; update_zero_flag()
    elif opcode == 0xD:
        flag_c = acc & 1; acc >>= 1; update_zero_flag()
    elif opcode == 0xE:
        high_bit = (acc >> 7) & 1; flag_c = high_bit; acc = ((acc << 1) | high_bit) & 0xFF; update_zero_flag()
    elif opcode == 0xF:
        run_halted = True
    if not run_halted:
        pc = next_pc
    show_run_state(executed_pc, current_ir)
    if DEBUG:
        print("PC={}".format(executed_pc), "IR={:02X}".format(current_ir), instruction_name(current_ir),
              "ACC={:02X}".format(acc), "OUT={:02X}".format(out_reg), "Z={}".format(flag_z), "C={}".format(flag_c))


def display_run_halted():
    lcd_line(0, "HALT IR:{:02X}".format(current_ir))
    lcd_line(1, "ACC:{:02X} OUT:{:02X}".format(acc, out_reg))
    set_led_bytes(current_ir, acc)


def display_run_error():
    lcd_line(0, "RUN ERROR")
    lcd_line(1, run_error)


all_drives_off(); leds_off(); lcd_init()
lcd_line(0, "COREWEAVE V2"); lcd_line(1, "CORE ROPE ROM"); sleep_ms(1200)
static_raw = read_hc165()
if DEBUG:
    print("HC165 STATIC RAW={:04X}".format(static_raw))

last_button = 1
last_button_time = 0
last_program_present = program_present()
last_data_present = data_present()
last_rotary_position = -1
force_display_update = True


def enter_mode(new_mode):
    global mode, cache_valid, force_display_update, last_rotary_position
    mode = new_mode; force_display_update = True; last_rotary_position = -1; lcd_cmd(0x01)
    names = ["TEXT","HEX","BINARY","RUN"]
    lcd_line(0, "MODE: " + names[mode])
    if mode == MODE_RUN:
        if program_present() and data_present():
            lcd_line(1, "P+D READY"); reset_cpu()
        else:
            lcd_line(1, "INSERT P + D"); clear_led_state()
    else:
        lcd_line(1, ""); cache_valid = False
    sleep_ms(250)


enter_mode(MODE_TEXT)

while True:
    now = ticks_ms()
    button = mode_button.value()
    if last_button == 1 and button == 0 and ticks_diff(now, last_button_time) > BUTTON_DEBOUNCE_MS:
        last_button_time = now
        enter_mode((mode + 1) % MODE_COUNT)
    last_button = button

    p_now, d_now = program_present(), data_present()
    if p_now != last_program_present or d_now != last_data_present:
        cache_valid = False; force_display_update = True
        if mode == MODE_RUN and not (p_now and d_now):
            run_halted = True; run_error = "CARD REMOVED"; clear_led_state()
            lcd_line(0, "RUN STOPPED"); lcd_line(1, "CARD REMOVED")
    last_program_present, last_data_present = p_now, d_now

    if mode != MODE_RUN:
        if not cache_valid:
            if p_now or d_now:
                program_card, data_card = scan_cards()
            else:
                program_card, data_card = [0]*8, [0]*8
            cache_valid = True; force_display_update = True
        position, _ = read_rotary()
        rotary_changed = position != last_rotary_position
        if force_display_update or rotary_changed:
            if not p_now and not d_now:
                lcd_line(0, "P: EMPTY"); lcd_line(1, "D: EMPTY"); clear_led_state()
            else:
                if mode == MODE_TEXT: display_text()
                elif mode == MODE_HEX: display_hex()
                elif mode == MODE_BINARY: display_binary()
                update_normal_leds()
            last_rotary_position = position
            force_display_update = False
    else:
        if not (p_now and d_now):
            clear_led_state()
        elif run_error is not None:
            display_run_error()
        elif run_halted:
            display_run_halted()
        elif ticks_diff(now, last_run_step) >= RUN_STEP_MS:
            cpu_step()
            if (current_ir >> 4) == 0x8:
                last_run_step = now + (RUN_OUT_STEP_MS - RUN_STEP_MS)
            else:
                last_run_step = now

    led_refresh_once()
    sleep_us(250)
