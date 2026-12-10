import ast
import json
from pathlib import Path
import unittest

# Execute pure controller classes, without initializing physical GPIO.
source = Path(__file__).parents[1] / 'firmware/coreweave.py'
tree = ast.parse(source.read_text())
nodes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
clock = [0]
ns = dict(json=json, ticks_ms=lambda: clock[0], ticks_diff=lambda a,b: ((a-b+(1<<29))%(1<<30))-(1<<29),
          ticks_add=lambda a,b:(a+b)%(1<<30), LONG_PRESS_MS=1000, DEBOUNCE_MS=30,
          SCAN_MS=100, STEP_MS=500, lcd_line=lambda *a:None)
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), 'exec'), ns)
CPU, Button, Link, App = (ns[k] for k in ('CPU','Button','Link','App'))

class UART:
    def __init__(self): self.output=bytearray()
    def write(self, data):
        n=min(7,len(data)); self.output.extend(data[:n]); return n
    def any(self): return 0

class Pin:
    def __init__(self, value=1): self.v=value
    def value(self): return self.v

class Hardware:
    def __init__(self):
        self.detect=[Pin(),Pin()]; self.button=Pin(); self.uart=UART()
        self.p=[0x40,0x51,0x20,0x02,0,0,0,0]; self.d=[3,5,0,0,0,0,0,0]
        self.leds=None
    def read_address(self,a): return self.p[a],self.d[a]
    def selected(self): return 0
    def display_leds(self,*args): self.leds=args

class Tests(unittest.TestCase):
    def test_add_fetches_physical_cards(self):
        c=CPU(); c.reset(); reads=[]
        def read(a):
            reads.append(a)
            return [0x40,0x51,0x20,0x02,0,0,0,0][a], [3,5,0,0,0,0,0,0][a]
        for _ in range(5): c.step(read)
        self.assertEqual((c.acc,c.b,c.out,c.state),(8,5,8,'halted'))
        self.assertEqual(reads,[0,0,1,1,2,3,4])

    def test_v2_matches_reference(self):
        import sys, random
        from dataclasses import replace
        sys.path.insert(0,str(source.parents[1]/'simulator'))
        from isa_v2 import CPU as Reference, State
        rng=random.Random(2040)
        for ir in range(256):
            for pc in range(8):
                for comparison in (None,'LT','EQ','GT'):
                    a,b,operand=(rng.randrange(256) for _ in range(3))
                    carry=rng.randrange(2)
                    c=CPU(); c.reset(); c.acc=a; c.b=b; c.c=carry; c.cmp=comparison; c.pc=pc
                    r=Reference(); r.state=State(a=a,b=b,c=carry,cmp=comparison,pc=pc)
                    c.step(lambda addr:(ir,operand))
                    r.step(lambda addr:ir,lambda addr:operand)
                    self.assertEqual((c.acc,c.b,c.out,c.c,c.cmp,c.pc,c.out_seq),
                                     (r.state.a,r.state.b,r.state.out,r.state.c,r.state.cmp,r.state.pc,r.state.out_seq))
                    self.assertEqual(c.state,{'RUNNING':'running','HALT':'halted','END':'end','ERROR':'error'}[r.state.status])
                    self.assertEqual(c.error,r.last.error)

    def test_v2_demos_and_output_identity(self):
        import sys
        sys.path.insert(0,str(source.parents[1]/'simulator'))
        from isa_v2 import DEMOS
        for name,d in DEMOS.items():
            c=CPU(); c.reset(); events=[]
            for _ in range(500):
                e=c.step(lambda addr:(d.program[addr],d.data[addr]))
                if e: events.append(e)
                if c.state!='running' or (not d.terminal and len(events)==len(d.expected)): break
            self.assertEqual(tuple(e['value'] for e in events),d.expected,name)
            self.assertEqual([e['seq'] for e in events],list(range(1,len(events)+1)))
            if d.terminal: self.assertEqual(c.state,'halted')
            old=c.run_id;c.reset();self.assertNotEqual(old,c.run_id)

    def test_read_error_is_atomic_and_stop_is_terminal(self):
        for ir in (0x02,0x20,0x40,0x51):
            c=CPU();c.reset();c.acc=8;c.b=3
            c.step(lambda addr:(ir,5),lambda:False)
            self.assertEqual((c.acc,c.b,c.out,c.pc,c.out_seq,c.state),(8,3,0,0,0,'error'))
            c.step(lambda addr:self.fail('stopped CPU fetched'))
        c=CPU();c.reset();c.step(lambda addr:(0x40,None))
        self.assertEqual(c.error,'READ_ERROR')

    def test_button_long_does_not_also_click(self):
        b=Button(); self.assertIsNone(b.update(0,0)); b.update(0,30)
        self.assertEqual(b.update(0,1030),'long')
        b.update(1,1100); self.assertIsNone(b.update(1,1130))
        b.update(0,1200); b.update(0,1230); b.update(1,1300)
        self.assertEqual(b.update(1,1330),'short')
    def test_handshake_ack_timeout_and_partial_uart(self):
        class Peer(UART):
            def __init__(self): super().__init__(); self.rx=bytearray()
            def any(self): return len(self.rx)
            def read(self,n): data=self.rx[:n]; del self.rx[:n]; return data
            def reply(self,msg): self.rx.extend((json.dumps(msg)+'\n').encode())
            def frames(self): return [json.loads(x) for x in self.output.decode().splitlines() if x]
        clock[0]=0; u=Peer(); link=Link(u); payload={'mode':'text'}
        def pump(a,b):
            for t in range(a,b,5): clock[0]=t; link.update(payload,t)
        pump(0,500)
        self.assertEqual([x['type'] for x in u.frames()],['hello'])
        u.reply(dict(v=2,type='hello_ack',session='wrong',profile='cw64-v1',width=64,height=64))
        pump(500,600); self.assertFalse(link.ready)
        u.reply(dict(v=2,type='hello_ack',session=link.session,profile='cw64-v1',width=64,height=64))
        pump(600,1000)
        self.assertEqual(u.frames()[-1]['type'],'frame')
        self.assertIsNotNone(link.wait_seq)
        u.reply(dict(v=2,type='frame_ack',session=link.session,seq=link.wait_seq))
        pump(1000,1100); self.assertIsNone(link.wait_seq)
        pump(1100,2300)
        self.assertEqual(u.frames()[-1]['type'],'frame')
        session=link.session; pump(2300,3500)
        self.assertNotEqual(session,link.session)
        self.assertEqual(u.frames()[-1]['type'],'hello')
        u.rx.extend(b'x'*2100+b'\n[]\nnot json\n')
        pump(3500,3700); self.assertFalse(link.ready)

    def test_screen_layout(self):
        clock[0]=0; app=App(Hardware()); app.present=[True,True]
        app.cards=[[72]*8,[80]*8]
        for mode in ('text','run'):
            app.mode=mode
            for debug in (False,True):
                frame=ns['Screen'].render(app,debug,False)
                for item in frame['items']:
                    self.assertLessEqual(item['x']+6*len(item['text']),64)
                    self.assertLessEqual(item['y']+8,64)
        app.mode='text'
        f=ns['Screen'].render(app,True,False)
        self.assertIn('01001000',[i['text'] for i in f['items']])

    def test_insertion_stability_hot_update_and_removal(self):
        clock[0]=0; h=Hardware(); app=App(h)
        for pin in h.detect: pin.v=0
        for t in range(0,400,5): clock[0]=t; app.update(t)
        self.assertEqual(app.cards,[h.p,h.d])
        h.d[0]=42
        for t in range(400,700,5): clock[0]=t; app.update(t)
        self.assertEqual(app.cards[1][0],42)
        app.mode='run'; app.cpu.reset(); h.detect[0].v=1
        app.update(705)
        self.assertEqual(app.cpu.state,'waiting'); self.assertIsNone(app.cards[0])
        self.assertEqual(h.leds,(0,0))
    def test_run_autostart_halt_and_reinsert(self):
        clock[0]=0; h=Hardware(); app=App(h); app.mode='run'; app.cpu.reset('waiting')
        for pin in h.detect: pin.v=0
        for t in range(0,2800,5): clock[0]=t; app.update(t)
        self.assertEqual((app.cpu.state,app.cpu.acc,app.cpu.out),('halted',8,8))
        h.detect[1].v=1; app.update(2800)
        self.assertEqual(app.cpu.state,'waiting')
        h.detect[1].v=0
        for t in range(2805,5600,5): clock[0]=t; app.update(t)
        self.assertEqual((app.cpu.state,app.cpu.out),('halted',8))

    def test_lcd_tracks_rotary_address_and_byte(self):
        clock[0]=0; h=Hardware(); app=App(h)
        for pin in h.detect: pin.v=0
        for t in range(0,400,5): clock[0]=t; app.update(t)
        self.assertEqual(app.lcd_cache[0], ''.join(chr(v) if 32 <= v <= 126 else '.' for v in h.p))
        h.selected=lambda:1
        app.update(405)
        app.update(450)
        self.assertEqual(app.lcd_cache[0], 'P1:51 01010001')
        self.assertEqual(app.lcd_cache[1], 'D1:05 00000101')
        self.assertEqual(h.leds,(0x51,5))
        self.assertTrue(all(len(line)<=16 for line in app.lcd_cache))
        app.update(5449)
        self.assertEqual(app.lcd_cache[0], 'P1:51 01010001')
        app.update(5450)
        self.assertFalse(app.lcd_cache[0].startswith('P1:'))

    def test_mode_banner_expires_without_blocking(self):
        clock[0]=0; h=Hardware(); app=App(h)
        h.button.v=0; app.update(0); app.update(35)
        h.button.v=1; app.update(100); app.update(135)
        self.assertEqual(app.mode,'run')
        self.assertEqual(app.lcd_cache,['RUN MODE','ISA 2.0'])
        app.update(836)
        self.assertEqual(app.lcd_cache[0],'WAIT P + D')

    def test_rotary_direction(self):
        class ADC:
            def __init__(self,v): self.v=v
            def read_u16(self): return self.v
        hw=object.__new__(ns['Hardware'])
        hw.rotary=ADC(0); self.assertEqual(hw.selected(),0)
        hw.rotary=ADC(65535); self.assertEqual(hw.selected(),7)

    def test_wraparound_button(self):
        b=Button(); start=(1<<30)-500
        b.update(0,start); b.update(0,start+30)
        self.assertEqual(b.update(0,530),'long')

if __name__ == '__main__': unittest.main()
