"""CoreWeave ISA 2.0 reference model; NOT RP2040 production firmware.

One step stages changes before optional read/commit validation. Memory callbacks
must raise ReadError on unreliable reads; numeric zero is valid data, not an error.
"""
from dataclasses import dataclass, replace
from typing import Optional

VERSION = '2.0'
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

class ReadError(Exception):
    pass

def byte(value):
    if type(value) is not int or not 0 <= value <= 255:
        raise ReadError('expected an unsigned byte')
    return value

def decode(code):
    if type(code) is not int or not 0 <= code <= 255:
        raise ValueError('not a byte')
    if code in FIXED:
        return FIXED[code], None
    base=code&0xf0
    if base in FAMILIES and (code&15)<8:
        return FAMILIES[base], code&7
    raise ValueError('undefined opcode')

@dataclass(frozen=True)
class State:
    a:int=0
    b:int=0
    out:int=0
    c:int=0
    cmp:Optional[str]=None
    pc:int=0
    status:str='RUNNING'
    out_seq:int=0

@dataclass(frozen=True)
class Output:
    run_id:int
    seq:int
    value:int
    source:str
    pc:int

@dataclass(frozen=True)
class Step:
    before:State
    after:State
    executed_pc:Optional[int]
    ir:Optional[int]
    output:Optional[Output]=None
    error:Optional[str]=None

class CPU:
    def __init__(self):
        self.run_id=0
        self.reset()

    def reset(self):
        self.run_id+=1
        self.state=State()
        self.last=None

    def pause(self):
        if self.state.status=='RUNNING':
            self.state=replace(self.state,status='PAUSED')

    def resume(self):
        if self.state.status=='PAUSED':
            self.state=replace(self.state,status='RUNNING')

    def step(self, read_program, read_data, validate_commit=None):
        old=self.state
        if old.status!='RUNNING':
            return Step(old,old,None,None)
        ir=None
        def fail(reason):
            self.state=replace(old,status='ERROR')
            self.last=Step(old,self.state,old.pc,ir,error=reason)
            return self.last
        try:
            ir=byte(read_program(old.pc))
        except ReadError:
            return fail('READ_ERROR')
        try:
            op,n=decode(ir)
        except ValueError:
            return fail('BAD_INSTRUCTION')
        if op in ('JE','JLT','JGT') and old.cmp is None:
            return fail('NO_COMPARE')
        operand=None
        try:
            if op in ('LDA','LDB'):
                operand=byte(read_data(n))
        except ReadError:
            return fail('READ_ERROR')
        a,b,out,c,cmp=old.a,old.b,old.out,old.c,old.cmp
        target=None; event=None; status='RUNNING'; seq=old.out_seq
        if op=='HALT':status='HALT'
        elif op=='NOP':pass
        elif op in ('OUT A','OUT B'):
            out=a if op=='OUT A' else b;seq+=1
            event=Output(self.run_id,seq,out,op[-1],old.pc)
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
        # Validate card presence/reliability before *any* staged change commits.
        try:
            if validate_commit is not None and validate_commit() is False:
                raise ReadError('commit rejected')
        except ReadError:
            return fail('READ_ERROR')
        if status=='HALT':pc=old.pc
        elif target is not None:pc=target  # Includes target 0 and P7 self-jump.
        elif old.pc==7:pc=7;status='END'
        else:pc=old.pc+1
        self.state=State(a,b,out,c,cmp,pc,status,seq)
        self.last=Step(old,self.state,old.pc,ir,event)
        return self.last

@dataclass(frozen=True)
class Demo:
    program:tuple
    data:tuple
    expected:tuple
    terminal:Optional[str]=None

def pad(values):
    assert len(values)<=8
    return tuple(values)+(0,)*(8-len(values))

DEMOS={
 'chase':Demo(pad([0x40,0x02,0x36,0x61]),pad([1]),(1,2,4,8,16,32,64,128,1)),
 'blink':Demo(pad([0x10,0x02,0x33,0x61]),pad([]),(0,255,0,255)),
 'fibonacci':Demo(pad([0x40,0x02,0x14,0x20,0x96,0x61,0]),pad([1]),(1,1,2,3,5,8,13,21,34,55,89,144,233),'HALT'),
 'triangular':Demo(pad([0x40,0x13,0x02,0x24,0x20,0x62]),pad([1]),tuple(n*(n+1)//2%256 for n in range(1,40))),
 'countdown':Demo(pad([0x40,0x02,0x75,0x23,0x61,0]),pad([5]),(5,4,3,2,1,0),'HALT'),
 'maximum':Demo(pad([0x40,0x51,0x26,0xc5,0x66,0x12,0x02,0]),pad([3,5]),(5,),'HALT'),
}

def run(program,data,max_steps=500,output_limit=None):
    cpu=CPU();outputs=[];trace=[]
    for _ in range(max_steps):
        if cpu.state.status!='RUNNING':break
        step=cpu.step(lambda a:program[a],lambda a:data[a]);trace.append(step)
        if step.output is not None:outputs.append(step.output)
        if output_limit and len(outputs)>=output_limit:break
    return cpu,outputs,trace

if __name__=='__main__':
    for name,demo in DEMOS.items():
        cpu,events,_=run(demo.program,demo.data,output_limit=None if demo.terminal else len(demo.expected))
        print(name,' '.join('%02X'%v for v in demo.program),[e.value for e in events],cpu.state.status)
