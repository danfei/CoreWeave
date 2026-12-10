"""Independent expected-value checks for the redesigned ISA 2.0."""
import sys,unittest,json,time
from pathlib import Path
from dataclasses import replace,asdict
sys.path.insert(0,str(Path(__file__).parents[1]/'simulator'))
from isa_v2 import CPU,State,ReadError,decode,DEMOS,run,pad
COUNT=0

def one(code,state,operand=0):
    global COUNT
    cpu=CPU();cpu.state=state
    step=cpu.step(lambda a:code,lambda a:operand)
    COUNT+=1
    return step.after,step

class ISAReview(unittest.TestCase):
    def test_01_all_encodings(self):
        fixed={0,1,2,3,0x10,0x11,0x12,0x13,0x14,0x20,0x21,0x22,0x23,0x24,0x25,0x26,
               0x30,0x31,0x32,0x33,0x34,0x35,0x36,0x37}
        legal=fixed|{16*hi+n for hi in range(4,14) for n in range(8)}
        self.assertEqual(len(legal),104)
        for ir in range(256):
            before=State(a=170,b=83,c=1,cmp='EQ',out=45,pc=3,out_seq=7)
            after,event=one(ir,before,119)
            self.assertEqual(after.status!='ERROR',ir in legal,hex(ir))
            if ir not in legal:
                self.assertEqual(after,replace(before,status='ERROR'))
                self.assertIsNone(event.output)
                self.assertEqual(event.error,'BAD_INSTRUCTION')
                with self.assertRaises(ValueError):decode(ir)
            else:decode(ir)

    def test_02_all_binary_pairs_and_carry(self):
        for a in range(256):
            for b in range(256):
                for carry in (0,1):
                    old=State(a=a,b=b,c=carry,cmp=('LT','EQ','GT',None)[(a+b)%4],out=91,pc=3,out_seq=4)
                    expected={
                        0x20:replace(old,a=(a+b)%256,c=int(a+b>=256),pc=4),
                        0x21:replace(old,a=(a-b)%256,c=int(a>=b),pc=4),
                        0x26:replace(old,cmp=('LT' if a<b else 'GT' if a>b else 'EQ'),pc=4),
                        0x30:replace(old,a=a&b,pc=4),
                        0x31:replace(old,a=a|b,pc=4),
                        0x32:replace(old,a=a^b,pc=4),
                        0x14:replace(old,a=b,b=a,pc=4),
                        0x12:replace(old,a=b,pc=4),
                        0x13:replace(old,b=a,pc=4),
                    }
                    for op,want in expected.items():
                        got,event=one(op,old)
                        if got!=want: self.fail((hex(op),old,got,want))
                        if event.output is not None:self.fail('spurious output')

    def test_03_all_unary_values_and_flags(self):
        for value in range(256):
            for carry in (0,1):
                for compare in (None,'LT','EQ','GT'):
                    old=State(a=value,b=255-value,c=carry,cmp=compare,out=19,out_seq=9,pc=0)
                    expected={0x10:dict(a=0),0x11:dict(b=0),
                      0x22:dict(a=(value+1)%256,c=int(value==255)),
                      0x23:dict(a=(value-1)%256,c=int(value!=0)),
                      0x24:dict(b=(256-value)%256,c=int(value==0)),
                      0x25:dict(b=(254-value)%256,c=int(value!=255)),
                      0x33:dict(a=255-value),0x34:dict(a=(2*value)%256,c=int(value>=128)),
                      0x35:dict(a=value//2,c=value%2),
                      0x36:dict(a=(2*value)%256+value//128),
                      0x37:dict(a=value//2+128*(value%2))}
                    for op,changes in expected.items():
                        got,_=one(op,old);self.assertEqual(got,replace(old,pc=1,**changes))

    def test_04_branches_all_addresses(self):
        for pc in range(8):
            for target in range(8):
                for a in (0,1,128,255):
                    for b in (0,1,128,255):
                        for carry in (0,1):
                            for cmp in (None,'LT','EQ','GT'):
                                old=State(a=a,b=b,c=carry,cmp=cmp,pc=pc)
                                conditions={0x60:True,0x70:a==0,0x80:b==0,0x90:carry==1,0xa0:carry==0,
                                            0xb0:cmp=='EQ',0xc0:cmp=='LT',0xd0:cmp=='GT'}
                                for base,take in conditions.items():
                                    got,event=one(base+target,old)
                                    if base>=0xb0 and cmp is None:
                                        want=replace(old,status='ERROR');self.assertEqual(event.error,'NO_COMPARE')
                                    elif take:want=replace(old,pc=target)
                                    elif pc==7:want=replace(old,status='END')
                                    else:want=replace(old,pc=pc+1)
                                    self.assertEqual(got,want)

    def test_05_memory_loads_and_read_counts(self):
        for base in (0x40,0x50):
            for target in range(8):
                for value in range(256):
                    old=State(a=11,b=29,c=1,cmp='LT',pc=3)
                    got,_=one(base+target,old,value)
                    self.assertEqual(got,replace(old,pc=4,**({'a':value} if base==0x40 else {'b':value})))
        for ir in range(256):
            calls=[];cpu=CPU();cpu.state=replace(cpu.state,cmp='EQ')
            cpu.step(lambda a:(calls.append(('P',a)) or ir),lambda a:(calls.append(('D',a)) or 23))
            expected=[('P',0)]
            if ir in list(range(0x40,0x48))+list(range(0x50,0x58)):expected.append(('D',ir&7))
            self.assertEqual(calls,expected)

    def test_06_program_end_and_stopped_idempotence(self):
        for ir in (1,2,3,0x20,0x40,0x50):
            old=State(a=1,b=2,pc=7)
            got,event=one(ir,old,5)
            self.assertEqual(got.status,'END');self.assertEqual(got.pc,7)
            if ir==2:self.assertEqual(event.output.value,1)
            if ir==3:self.assertEqual(event.output.value,2)
        got,_=one(0,State(a=1,b=2,pc=7));self.assertEqual(got.status,'HALT')
        for status in ('HALT','END','ERROR','PAUSED'):
            cpu=CPU();cpu.state=State(a=19,b=20,pc=7,status=status,out_seq=5)
            old=cpu.state
            for _ in range(3):
                result=cpu.step(lambda a:self.fail('stopped fetch'),lambda a:self.fail('stopped data'))
                self.assertEqual(cpu.state,old);self.assertIsNone(result.output)

    def test_07_faults_atomicity_and_pause(self):
        def fail(*args):raise ReadError('injected')
        for ir in (2,3,0x20,0x24,0x40,0x51,0x67,0):
            for where in ('fetch','commit'):
                cpu=CPU();cpu.state=State(a=254,b=3,out=77,c=1,cmp='GT',pc=3,out_seq=9);old=cpu.state
                result=cpu.step(fail if where=='fetch' else lambda a:ir,lambda a:25,fail if where=='commit' else None)
                self.assertEqual(cpu.state,replace(old,status='ERROR'));self.assertIsNone(result.output)
                self.assertEqual(result.error,'READ_ERROR')
        for invalid in (-1,256,None,True,'12'):
            for where in ('fetch','data'):
                cpu=CPU();old=cpu.state
                result=cpu.step(lambda a:invalid if where=='fetch' else 0x40,lambda a:invalid)
                self.assertEqual(cpu.state,replace(old,status='ERROR'));self.assertIsNone(result.output)
        cpu=CPU();old=cpu.state;self.assertEqual(cpu.step(lambda a:0x50,fail).error,'READ_ERROR')
        self.assertEqual(cpu.state,replace(old,status='ERROR'))
        cpu=CPU();cpu.state=State(a=9,b=2,c=1,cmp='GT',out=77,pc=2,out_seq=5)
        old=cpu.state;cpu.pause();cpu.step(lambda a:self.fail('pause fetch'),fail);cpu.resume()
        self.assertEqual(cpu.state,old)
        r=cpu.step(lambda a:2,fail);self.assertEqual(r.output.seq,6)
        previous_run=cpu.run_id;cpu.reset();self.assertNotEqual(cpu.run_id,previous_run);self.assertEqual(cpu.state,State())

    def test_08_examples_and_all_countdowns(self):
        for name,demo in DEMOS.items():
            cpu,events,trace=run(demo.program,demo.data,output_limit=None if demo.terminal else len(demo.expected))
            self.assertEqual(tuple(e.value for e in events),demo.expected,name)
            if demo.terminal:self.assertEqual(cpu.state.status,demo.terminal,name)
            self.assertEqual([e.seq for e in events],list(range(1,len(events)+1)))
        demo=DEMOS['fibonacci'];cpu,events,trace=run(demo.program,demo.data)
        self.assertEqual((cpu.state.a,cpu.state.b,cpu.state.out,cpu.state.c,cpu.state.pc),(121,233,233,1,6))
        self.assertEqual([e.value for e in events[:2]],[1,1]);self.assertNotEqual(events[0].seq,events[1].seq)
        for start in range(256):
            cpu,events,_=run(DEMOS['countdown'].program,pad([start]),max_steps=1100)
            self.assertEqual([e.value for e in events],list(range(start,-1,-1)))
            self.assertEqual(cpu.state.status,'HALT')
        for a in range(256):
            for b in range(256):
                cpu,events,_=run(DEMOS['maximum'].program,pad([a,b]),max_steps=9)
                if len(events)!=1 or events[0].value!=max(a,b) or cpu.state.status!='HALT':self.fail((a,b))

    def test_09_compare_snapshot_and_stale_carry_documented(self):
        cpu,events,_=run(pad([0x40,0x51,0x26,0x10,0xd6,0,3,0]),pad([9,2]))
        self.assertEqual([e.value for e in events],[2]) # CMP result survives CLR A.
        cpu,_,_=run(pad([0x40,0x51,0x20,0x24,0x96,0,1,0]),pad([255,1]))
        self.assertEqual(cpu.state.pc,5) # INC B clears ADD's earlier carry.
        cpu=CPU();cpu.state=State(a=0,b=1,cmp='GT')
        after=cpu.step(lambda a:0x77,lambda a:0).after
        self.assertEqual(after.pc,7) # JAZ ignores prior comparison.

if __name__=='__main__':
    start=time.monotonic()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ISAReview))
    report={'isa':'2.0 redesigned, incompatible with V1','passed':result.wasSuccessful(),
            'test_groups':result.testsRun,'single_step_cases':COUNT,
            'maximum_demo_pairs':65536,'countdown_start_values':256,'demonstrations':len(DEMOS),
            'seconds':round(time.monotonic()-start,3)}
    out=Path(__file__).parents[1]/'simulator/isa_v2_test_report.json';out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False));sys.exit(0 if result.wasSuccessful() else 1)
