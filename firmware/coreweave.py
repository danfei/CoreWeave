# CoreWeave ISA 2.0 production firmware (incompatible with ISA V1).
from machine import Pin, ADC, UART
from time import sleep_ms, sleep_us, ticks_ms, ticks_diff, ticks_add
import json

SCAN_MS = 100
STEP_MS = 500
LONG_PRESS_MS = 1000
DEBOUNCE_MS = 30

lcd_rs, lcd_e = Pin(11, Pin.OUT), Pin(12, Pin.OUT)
lcd_d4, lcd_d5 = Pin(13, Pin.OUT), Pin(14, Pin.OUT)
lcd_d6, lcd_d7 = Pin(15, Pin.OUT), Pin(16, Pin.OUT)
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



class Hardware:
    def __init__(self):
        self.drives = [Pin(n, Pin.OUT, value=0) for n in range(8)]
        self.detect = [Pin(n, Pin.IN, Pin.PULL_UP) for n in (8, 9)]
        self.button = Pin(10, Pin.IN, Pin.PULL_UP)
        self.load = Pin(17, Pin.OUT, value=1)
        self.clock = Pin(18, Pin.OUT, value=0)
        self.serial = Pin(19, Pin.IN)
        self.latch = Pin(22, Pin.OUT, value=0)
        self.led_clock = Pin(26, Pin.OUT, value=0)
        self.led_data = Pin(27, Pin.OUT, value=0)
        self.rotary = ADC(28)
        self.uart = UART(1, baudrate=115200, bits=8, parity=None, stop=1,
                         tx=Pin(20), rx=Pin(21), timeout=0, timeout_char=0)
        self.leds = (0, 0)
        self.write_leds(0, 0)

    def write_leds(self, p, d):
        self.latch.value(0)
        for value in (d, p):
            for bit in range(7, -1, -1):
                self.led_data.value((value >> bit) & 1)
                self.led_clock.value(1)
                sleep_us(2)
                self.led_clock.value(0)
                sleep_us(2)
        self.latch.value(1)
        sleep_us(2)
        self.latch.value(0)

    def display_leds(self, p, d):
        if self.leds != (p, d):
            self.leds = (p, d)
            self.write_leds(p, d)

    def read_address(self, address):
        self.write_leds(0, 0)
        try:
            for drive in self.drives:
                drive.value(0)
            sleep_ms(5)
            self.drives[address].value(1)
            try:
                sleep_us(50)
            finally:
                self.drives[address].value(0)
            sleep_us(100)
            self.load.value(0)
            sleep_us(3)
            self.load.value(1)
            sleep_us(3)
            raw = 0
            for _ in range(16):
                raw = (raw << 1) | self.serial.value()
                self.clock.value(1)
                sleep_us(2)
                self.clock.value(0)
                sleep_us(2)
            core = raw ^ 0xFFFF
            return core & 255, (core >> 8) & 255
        finally:
            self.write_leds(*self.leds)

    def selected(self):
        return min(7, (self.rotary.read_u16() * 7 + 32767) // 65535)


class Button:
    def __init__(self):
        self.raw = self.stable = 1
        self.changed = self.pressed = 0
        self.long_sent = False

    def update(self, raw, now):
        if raw != self.raw:
            self.raw, self.changed = raw, now
        if raw != self.stable and ticks_diff(now, self.changed) >= DEBOUNCE_MS:
            self.stable = raw
            if raw == 0:
                self.pressed, self.long_sent = now, False
            elif not self.long_sent:
                return 'short'
        if self.stable == 0 and not self.long_sent and ticks_diff(now, self.pressed) >= LONG_PRESS_MS:
            self.long_sent = True
            return 'long'
        return None


class ReadError(Exception):
    pass


class CPU:
    FIXED = {
        0x00:'HALT', 0x01:'NOP', 0x02:'OUT A', 0x03:'OUT B',
        0x10:'CLR A', 0x11:'CLR B', 0x12:'MOV A,B', 0x13:'MOV B,A', 0x14:'SWAP',
        0x20:'ADD', 0x21:'SUB', 0x22:'INC A', 0x23:'DEC A',
        0x24:'INC B', 0x25:'DEC B', 0x26:'CMP',
        0x30:'AND', 0x31:'OR', 0x32:'XOR', 0x33:'NOT',
        0x34:'SHL', 0x35:'SHR', 0x36:'ROL', 0x37:'ROR',
    }
    FAMILIES = {0x40:'LDA',0x50:'LDB',0x60:'JMP',0x70:'JAZ',0x80:'JBZ',
                0x90:'JC',0xa0:'JNC',0xb0:'JE',0xc0:'JLT',0xd0:'JGT'}
    def __init__(self):
        import os
        self.boot_id = ''.join('%02x' % b for b in os.urandom(8))
        self.generation = 0
        self.reset('idle')

    def reset(self, state='running'):
        self.generation += 1
        self.run_id = self.boot_id + '-%d' % self.generation
        self.pc = self.ir = self.acc = self.b = self.out = self.c = 0
        self.cmp = None
        self.out_seq = 0
        self.output = None
        self.state, self.error = state, None
        self.executed_pc = 0

    @classmethod
    def decode(cls, code):
        if code in cls.FIXED:
            return cls.FIXED[code], None
        base, arg = code & 0xf0, code & 15
        if base in cls.FAMILIES and arg < 8:
            return cls.FAMILIES[base], arg
        raise ValueError('BAD_INSTRUCTION')

    def name(self):
        try:
            op, arg = self.decode(self.ir)
            return op if arg is None else op + ' ' + str(arg)
        except ValueError:
            return 'BAD OPCODE'

    @staticmethod
    def byte(value):
        if type(value) is not int or not 0 <= value <= 255:
            raise ReadError()
        return value

    def snapshot(self):
        return dict(isa='2.0', state=self.state, pc=self.pc,
                    executed_pc=self.executed_pc, ir=self.ir, a=self.acc,
                    b=self.b, out=self.out, c=self.c, cmp=self.cmp,
                    run_id=self.run_id, out_seq=self.out_seq,
                    last_output=self.output, error=self.error)

    def fail(self, error):
        self.state, self.error = 'error', error

    def step(self, read, validate_commit=None):
        if self.state != 'running':
            return
        self.executed_pc = self.pc
        try:
            self.ir = self.byte(read(self.pc)[0])
        except (ReadError, CardRemoved):
            self.fail('READ_ERROR'); return
        try:
            op, n = self.decode(self.ir)
        except ValueError:
            self.fail('BAD_INSTRUCTION'); return
        if op in ('JE','JLT','JGT') and self.cmp is None:
            self.fail('NO_COMPARE'); return
        operand = None
        try:
            if op in ('LDA','LDB'):
                operand = self.byte(read(n)[1])
        except (ReadError, CardRemoved):
            self.fail('READ_ERROR'); return
        a,b,out,c,cmp = self.acc,self.b,self.out,self.c,self.cmp
        target = None
        event = None
        state = 'running'
        seq = self.out_seq
        if op=='HALT':state='halted'
        elif op=='NOP':pass
        elif op in ('OUT A','OUT B'):
            out=a if op=='OUT A' else b;seq+=1
            event=dict(run_id=self.run_id, seq=seq, value=out, source=op[-1], pc=self.pc)
        elif op=='CLR A':a=0
        elif op=='CLR B':b=0
        elif op=='MOV A,B':a=b
        elif op=='MOV B,A':b=a
        elif op=='SWAP':a,b=b,a
        elif op=='ADD':r=a+b;a=r&255;c=int(r>255)
        elif op=='SUB':c=int(a>=b);a=(a-b)&255
        elif op=='INC A':c=int(a==255);a=(a+1)&255
        elif op=='DEC A':c=int(a>0);a=(a-1)&255
        elif op=='INC B':c=int(b==255);b=(b+1)&255
        elif op=='DEC B':c=int(b>0);b=(b-1)&255
        elif op=='CMP':cmp='LT' if a<b else 'EQ' if a==b else 'GT'
        elif op=='AND':a=a&b
        elif op=='OR':a=a|b
        elif op=='XOR':a=a^b
        elif op=='NOT':a=a^255
        elif op=='SHL':c=(a>>7)&1;a=(a<<1)&255
        elif op=='SHR':c=a&1;a=a>>1
        elif op=='ROL':a=((a<<1)|(a>>7))&255
        elif op=='ROR':a=(a>>1)|((a&1)<<7)
        elif op=='LDA':a=operand
        elif op=='LDB':b=operand
        elif op in ('JMP','JAZ','JBZ','JC','JNC','JE','JLT','JGT'):
            take={'JMP':True,'JAZ':a==0,'JBZ':b==0,'JC':c==1,
                  'JNC':c==0,'JE':cmp=='EQ','JLT':cmp=='LT','JGT':cmp=='GT'}[op]
            if take:target=n
        else:raise AssertionError(op)
        try:
            if validate_commit is not None and validate_commit() is False:
                raise ReadError()
        except (ReadError, CardRemoved):
            self.fail('READ_ERROR'); return
        if state == 'halted':
            pc = self.pc
        elif target is not None:
            pc = target
        elif self.pc == 7:
            pc, state = 7, 'end'
        else:
            pc = self.pc + 1
        self.acc,self.b,self.out,self.c,self.cmp = a,b,out,c,cmp
        self.pc,self.state,self.out_seq = pc,state,seq
        if event is not None:
            self.output = event
        return event


class Screen:
    @staticmethod
    def render(app, debug, banner):
        items = []
        def put(y, text, color='FFFFFF'):
            items.append(dict(x=2, y=y, color=color, text=text[:10]))
        mode = app.mode
        view = 'normal'
        if banner:
            view = 'banner'
            put(22, 'TEXT MODE' if mode == 'text' else 'RUN MODE')
        elif mode == 'text':
            view = 'debug' if debug else 'normal'
            put(0, 'TEXT  A%d' % app.selected if debug else 'TEXT', '808080')
            for i, role in enumerate(('P', 'D')):
                y = 12 if i == 0 else 38
                color = 'FF4040' if i == 0 else '40FF60'
                card = app.cards[i]
                if card is None:
                    put(y, 'PROGRAM' if i == 0 else 'DATA', color)
                    put(y+10, 'READING' if app.present[i] else 'NO CARD')
                elif debug:
                    v = card[app.selected]
                    put(y, '%s %02X %s' % (role, v, chr(v) if 32 <= v <= 126 else '.'), color)
                    put(y+10, '{:08b}'.format(v))
                else:
                    put(y, 'PROGRAM' if i == 0 else 'DATA', color)
                    put(y+10, ''.join(chr(v) if 32 <= v <= 126 else '.' for v in card))
        else:
            c = app.cpu
            if c.state == 'waiting':
                put(0, 'WAIT', '808080')
                put(22, 'READING' if all(app.present) else 'INSERT P+D')
            else:
                put(0, 'ERROR' if c.error else 'HALT' if c.state == 'halted' else 'END' if c.state == 'end' else 'RUN ISA2', '808080')
                put(11, 'P%d>%d %02X' % (c.executed_pc, c.pc, c.ir), 'FF4040')
                put(22, c.error if c.error else c.name())
                put(34, 'A%02X B%02X' % (c.acc, c.b), '40FF60')
                put(45, 'OUT:%03d' % c.out)
                put(56, 'C%d CMP:%s' % (c.c, c.cmp or '--'))
        return dict(mode=mode, view=view, clear=True, font='6x8', bg='000000',
                    items=items, cpu=app.cpu.snapshot(), output_policy='latest')



class Link:
    def __init__(self, uart):
        import os
        self.uart = uart
        self.seed = ''.join('%02x' % b for b in os.urandom(8))
        self.generation = 0
        self.rx = bytearray()
        self.discard = False
        self.restart(ticks_ms())

    def restart(self, now):
        self.generation += 1
        self.session = 'cw-' + self.seed + '-%d' % self.generation
        self.ready = False
        # LF resynchronizes a receiver after a stalled partial transmission.
        self.pending = b'\n'
        self.tx_kind = None
        self.tx_started = now
        self.wait_seq = None
        self.seq = 0
        self.last_payload = None
        self.last_hello = self.last_sent = ticks_add(now, -1000)
        self.rx = bytearray()
        self.discard = False

    def receive(self, now):
        if not self.uart.any(): return
        data = self.uart.read(min(256, self.uart.any())) or b''
        for b in data:
            if b == 10:
                if not self.discard and self.rx:
                    try: msg = json.loads(self.rx.decode())
                    except (ValueError, UnicodeError): msg = None
                    if isinstance(msg, dict) and msg.get('v') == 2 and msg.get('session') == self.session:
                        if (not self.ready and msg.get('type') == 'hello_ack'
                            and msg.get('profile') == 'cw64-v1'
                            and msg.get('width') == 64 and msg.get('height') == 64):
                            self.ready = True
                        elif (self.ready and msg.get('type') == 'frame_ack'
                              and self.wait_seq is not None and msg.get('seq') == self.wait_seq):
                            self.wait_seq = None
                self.rx = bytearray()
                self.discard = False
            elif not self.discard:
                if len(self.rx) < 2048: self.rx.append(b)
                else:
                    self.rx = bytearray()
                    self.discard = True

    def queue(self, msg, kind, now):
        msg.update(v=2, type=kind, session=self.session)
        self.pending = (json.dumps(msg) + '\n').encode()
        self.tx_kind, self.tx_started = kind, now

    def update(self, payload, now):
        self.receive(now)
        if ((self.pending and ticks_diff(now, self.tx_started) >= 1000) or
            (self.wait_seq is not None and ticks_diff(now, self.last_sent) >= 1000)):
            self.restart(now)
        if not self.pending:
            if not self.ready and ticks_diff(now, self.last_hello) >= 1000:
                self.queue(dict(device='CoreWeave', isa='2.0', output_policy='latest', profile='cw64-v1', width=64, height=64), 'hello', now)
            elif self.ready and self.wait_seq is None:
                elapsed = ticks_diff(now, self.last_sent)
                if elapsed >= 100 and (payload != self.last_payload or elapsed >= 1000):
                    frame = dict(payload)
                    frame['seq'] = self.seq
                    self.frame_seq = self.seq
                    self.seq = (self.seq + 1) & 0xFFFFFFFF
                    self.last_payload = payload
                    self.queue(frame, 'frame', now)
        if self.pending:
            count = self.uart.write(self.pending[:32]) or 0
            self.pending = self.pending[count:]
            if not self.pending:
                if self.tx_kind == 'hello': self.last_hello = now
                elif self.tx_kind == 'frame':
                    self.last_sent, self.wait_seq = now, self.frame_seq
                self.tx_kind = None


class CardRemoved(Exception):
    pass


class App:
    def __init__(self, hw):
        self.hw, self.cpu, self.button = hw, CPU(), Button()
        self.link = Link(hw.uart)
        self.mode = 'text'
        self.present = [False, False]
        self.detect_since = [None, None]
        self.cards = [None, None]
        self.candidate = [None, None]
        self.scan = [[0] * 8, [0] * 8]
        self.address = 0
        self.scan_started = ticks_ms()
        self.next_scan = self.next_step = ticks_ms()
        self.lcd_cache = None
        self.selected = hw.selected()
        self.rotary_candidate = self.selected
        self.rotary_since = ticks_ms()
        self.debug_until = ticks_ms()
        self.banner_until = ticks_ms()

    def poll_presence(self, now):
        changed = False
        for i, pin in enumerate(self.hw.detect):
            inserted = pin.value() == 0
            if not inserted:
                self.detect_since[i] = None
                if self.present[i]:
                    self.present[i] = False
                    changed = True
            elif not self.present[i]:
                if self.detect_since[i] is None:
                    self.detect_since[i] = now
                elif ticks_diff(now, self.detect_since[i]) >= 30:
                    self.present[i] = True
                    changed = True
            if not self.present[i]:
                self.cards[i] = self.candidate[i] = None
        if changed:
            self.cards = [None, None]
            self.candidate = [None, None]
            self.address = 0
            self.next_scan = now
            if self.mode == 'run':
                self.cpu.reset('waiting')

    def physical_read(self, address):
        if any(pin.value() for pin in self.hw.detect):
            raise CardRemoved()
        result = self.hw.read_address(address)
        if any(pin.value() for pin in self.hw.detect):
            raise CardRemoved()
        return result

    def scan_once(self, now):
        if not any(self.present) or ticks_diff(now, self.next_scan) < 0:
            return
        if self.address == 0:
            self.scan_started = now
        pair = self.hw.read_address(self.address)
        for i in range(2):
            self.scan[i][self.address] = pair[i]
        self.address += 1
        if self.address == 8:
            self.address = 0
            for i in range(2):
                if self.present[i]:
                    new = self.scan[i][:]
                    if new == self.candidate[i]:
                        self.cards[i] = new
                    self.candidate[i] = new
            self.next_scan = ticks_add(self.scan_started, SCAN_MS)

    def update(self, now):
        self.poll_presence(now)
        event = self.button.update(self.hw.button.value(), now)
        if event == 'short':
            self.mode = 'run' if self.mode == 'text' else 'text'
            self.cpu.reset('waiting' if self.mode == 'run' else 'idle')
            self.banner_until = ticks_add(now, 700)
            self.debug_until = now
        elif event == 'long' and self.mode == 'run':
            self.cpu.reset('waiting')
        self.scan_once(now)
        ready = all(self.present) and all(card is not None for card in self.cards)
        if self.mode == 'run':
            if self.cpu.state == 'waiting' and ready:
                self.cpu.reset()
                self.next_step = now
            if self.cpu.state == 'running' and ticks_diff(now, self.next_step) >= 0:
                try:
                    self.cpu.step(self.physical_read, lambda: not any(pin.value() for pin in self.hw.detect))
                except CardRemoved:
                    self.cpu.reset('waiting')
                    self.cards = [None, None]
                    self.candidate = [None, None]
                    self.address = 0
                self.next_step = ticks_add(ticks_ms(), STEP_MS)
        raw_selected = self.hw.selected()
        if raw_selected != self.rotary_candidate:
            self.rotary_candidate = raw_selected
            self.rotary_since = now
        elif raw_selected != self.selected and ticks_diff(now, self.rotary_since) >= 40:
            self.selected = raw_selected
            if self.mode == 'text':
                self.debug_until = ticks_add(now, 5000)
        selected = self.selected
        debug_visible = ticks_diff(self.debug_until, now) > 0
        if self.mode == 'text':
            values = [card[selected] if card is not None else 0 for card in self.cards]
            lines = []
            for i, role in enumerate(('P', 'D')):
                card = self.cards[i]
                text = 'NO CARD' if not self.present[i] else 'READING...' if card is None else ''.join(chr(v) if 32 <= v <= 126 else '.' for v in card)
                if debug_visible:
                    prefix = '{}{}:{:02X} '.format(role, selected, card[selected]) if card is not None else '{}{}: '.format(role, selected)
                    if card is not None:
                        text = '{:08b}'.format(card[selected])
                else:
                    prefix = ''
                lines.append(prefix + text)
        else:
            values = [self.cpu.ir, self.cpu.acc]
            if self.cpu.state == 'waiting':
                lines = ['WAIT P + D', 'READING...' if all(self.present) else 'INSERT CARDS']
            elif self.cpu.error:
                lines = [self.cpu.error, 'P{} IR:{:02X}'.format(self.cpu.executed_pc, self.cpu.ir)]
            else:
                lines = ['P{} {:02X} {}'.format(self.cpu.executed_pc, self.cpu.ir, self.cpu.name()),
                         'A{:02X} B{:02X} O{:02X} {}'.format(self.cpu.acc, self.cpu.b, self.cpu.out,
                         'H' if self.cpu.state == 'halted' else 'E' if self.cpu.state == 'end' else 'R')]
        if ticks_diff(self.banner_until, now) > 0:
            lines = ['TEXT MODE' if self.mode == 'text' else 'RUN MODE', 'ISA 2.0']
        self.hw.display_leds(*values)
        if lines != self.lcd_cache:
            for row, line in enumerate(lines):
                lcd_line(row, line)
            self.lcd_cache = lines
        self.link.update(Screen.render(self, debug_visible,
                                       ticks_diff(self.banner_until, now) > 0), ticks_ms())


def main():
    hw = Hardware()
    lcd_init()
    app = App(hw)
    print('CoreWeave ISA 2.0; TEXT/RUN; UART1 115200 JSON v2 handshake')
    lcd_line(0, 'CoreWeave ISA2.0')
    lcd_line(1, 'TEXT / RUN')
    sleep_ms(700)
    try:
        while True:
            app.update(ticks_ms())
            sleep_ms(5)
    finally:
        for drive in hw.drives:
            drive.value(0)
        hw.write_leds(0, 0)


if __name__ == '__main__':
    main()
