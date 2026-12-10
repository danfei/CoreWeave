from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color
from reportlab.lib.utils import ImageReader
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from pathlib import Path
import math, re, os
ROOT=Path(__file__).parent
pdfmetrics.registerFont(TTFont('CN',os.environ.get('COREWEAVE_CJK_FONT','/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf')))
pdfmetrics.registerFont(TTFont('Mono',os.environ.get('COREWEAVE_MONO_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')))
pdfmetrics.registerFont(TTFont('Latin',os.environ.get('COREWEAVE_LATIN_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')))
M=72/25.4; W,H=297*M,210*M
INK='#292C25'; GREEN='#384F40'; ORANGE='#BB5B32'; PAPER='#F7F0DF'; MUTED='#716C5D'
c=canvas.Canvas(str(ROOT/'CoreWeave_MakerFaire_Retro_Bilingual.pdf'),pagesize=(W,H))
c.setTitle('CoreWeave 织码 | Maker Faire 三折页 | ISA 2.0'); c.setAuthor('CoreWeave / SZDIY')
def rect(x,y,w,h,col):
 c.setFillColor(HexColor(col)); c.rect(x*M,H-(y+h)*M,w*M,h*M,fill=1,stroke=0)
def txt(x,y,s,size=9,col=INK,font='CN'):
 c.setFillColor(HexColor(col))
 obj=c.beginText(x*M,H-y*M-size)
 for run in re.findall(r'[\u2e80-\uffef]+|[^\u2e80-\uffef]+',s):
  obj.setFont(('CN' if ord(run[0])>=0x2e80 and ord(run[0])<=0xffef else 'Latin') if font=='CN' else font,size)
  obj.textOut(run)
 c.drawText(obj)
def para(x,y,w,s,size=9,col=INK,leading=1.55):
 style=ParagraphStyle('p',fontName='CN',fontSize=size,leading=size*leading,textColor=HexColor(col),wordWrap='CJK')
 parts=re.split(r'(<[^>]+>)',s)
 s=''.join(part if part.startswith('<') else re.sub(r'[^\u2e80-\uffef]+',lambda m:'<font name="Latin">'+m.group(0)+'</font>',part) for part in parts)
 p=Paragraph(s,style);a,b=p.wrap(w*M,400*M);p.drawOn(c,x*M,H-y*M-b);return y+b/M

def heading(x,k,title):
 txt(x,12,k,8,GREEN,'Mono');txt(x,20,title,17);rect(x,33,13,1,ORANGE)
def smallhead(x,y,s): txt(x,y,s,11,GREEN)
def foot(x,w,n):
 rect(x+8,198,w-16,.2,'#C6BCA5')
 txt(x+8,201,'织码 / COREWEAVE · 指南 / GUIDE',6.2,MUTED)
def base(widths,labels):
 rect(0,0,297,210,PAPER)
 x=0
 for w,n in zip(widths,labels):
  foot(x,w,n)
  rect(x+8,5,9,.6,ORANGE);rect(x+19,5,w-27,.2,'#C6BCA5')
  x+=w
 for x in [widths[0],sum(widths[:2])]:
  c.setStrokeColor(HexColor('#A89B7E'));c.setLineWidth(.4);c.setDash(2,3)
  c.line(x*M,H-2*M,x*M,H-6*M);c.line(x*M,2*M,x*M,6*M);c.setDash()
def table(x,y,width,heads,rows,colwidths,rowh=6,size=8):
 rect(x,y,width,rowh,GREEN)
 xx=x
 for h,w in zip(heads,colwidths):txt(xx+1.5,y+1,h,size,'#FFFFFF');xx+=w
 for i,row in enumerate(rows):
  yy=y+(i+1)*rowh
  if i%2==0:rect(x,yy,width,rowh,'#EAE2CD')
  xx=x
  for val,w in zip(row,colwidths):txt(xx+1.5,yy+1,str(val),size);xx+=w
 return y+(len(rows)+1)*rowh

def en(x,y,w,t,size=8):
 st=ParagraphStyle('en',fontName='Latin',fontSize=size,leading=size*1.35,textColor=HexColor(MUTED))
 p=Paragraph(t,st);_,h=p.wrap(w*M,400*M);p.drawOn(c,x*M,H-y*M-h);return y+h/M
base([97,100,100],['','',''])
heading(8,'ASCII / CHARACTER LOOKUP','把字符变成导线')
para(8,39,81,'字符 / HEX 十六进制 / BIN 二进制',8.5)
en(8,46,81,'One character = one byte. Bits run left to right: D7-D0.',8)
chars=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')+[' ','!','?','.',',',':','-','/','(',')','+','=']
rows=[]
for i in range(24):
 row=[]
 for j in range(2):
  ch=chars[i+j*24];row += [('SP' if ch==' ' else ch),f'{ord(ch):02X}',f'{ord(ch):08b}']
 rows.append(row)
table(8,58,81,['字','HEX','BIN','字','HEX','BIN'],rows,[7,8,25.5]*2,4.6,7.5)
txt(8,176,'D = 44 = 01000100',10,GREEN,'Mono')
para(8,183,81,'D6、D2 穿芯，其余绕过。SP = 空格。',8)
en(8,189,81,'Thread D6 and D2; bypass the rest. SP = space. Lowercase a-z: HEX 61-7A.',7.5)
heading(105,'ORIGIN / HOW IT WORKS','从登月程序到手中磁卡')
para(105,39,84,'阿波罗制导计算机用磁芯绳存储器保存固定程序：导线穿过或绕过磁芯，把代码编织成实体。',8.5)
en(105,53,84,'Apollo used core-rope memory for fixed programs: wires through or around cores physically encoded bits.',8)
para(105,69,84,'CoreWeave 借用穿线存储思想，以现代微控制器读取磁卡，并非阿波罗计算机的复制品。',8.2)
en(105,82,84,'CoreWeave uses modern electronics to read wired cards. It is inspired by, not a replica of, Apollo hardware.',7.8)
sections=[
 ('01 / 穿线路径就是数据 · Wired bits',
  '每卡8条地址线、8个数据位。对一个地址，穿过某位磁环编码为1，绕过为0；8位组成一个字节。',
  'Each card has 8 addresses and 8 bit positions. For each address, through a core encodes 1; bypass encodes 0.'),
 ('02 / 用变化的磁场读出 · Induction',
  '选中地址线并发出短电流脉冲。变化的磁通在感应绕组中产生电压，读出电路将信号判为0或1。',
  'A short current pulse selects a wire. Changing magnetic flux induces a voltage in the sense winding; the circuit detects each bit.'),
 ('03 / 字节如何变成程序 · Execution',
  'TEXT将字节译成ASCII；RUN把程序卡字节译成指令，操纵主控内的A/B寄存器，并提交输出。',
  'TEXT decodes ASCII. RUN decodes instructions, updates A/B registers in the controller, and submits output.')]
y=95
for title,cn,eng in sections:
 txt(105,y,title,9,GREEN)
 bottom=para(105,y+6,84,cn,8,leading=1.4)
 bottom=en(105,bottom+1.5,84,eng,7.5)
 y=bottom+3.5
bottom=para(105,y,84,'信息保存在导线路径中，断电不丢失；改写须重新穿线。磁卡只读，计算发生在主控中。',7.5,leading=1.35)
en(105,bottom+1,84,'Wiring retains data without power. Rewire to edit; the controller performs the computation.',7.2)
c.linkURL('https://www.nasa.gov/wp-content/uploads/static/history/computers/Ch2-5.html',(105*M,H-66*M,189*M,H-39*M),relative=0)

# Cover: warm paper, instrument-label typography and core-rope diagram.
rect(197,0,100,197,'#EFE4C9')
rect(205,11,84,8,GREEN);txt(208,13,'MAKER FAIRE / FIELD GUIDE',8,'#FFFFFF','Mono')
txt(205,30,'CoreWeave',26,INK,'Mono');txt(205,46,'织码',32,INK)
para(205,70,84,'把代码穿进磁环，<br/>让计算过程看得见。',14,GREEN)
en(205,90,84,'Thread your code. See computation happen.',10)
for i in range(8):
 x=208+i*10.3
 c.setStrokeColor(HexColor(GREEN));c.setLineWidth(1.4);c.circle(x*M,H-115*M,3.3*M,fill=0,stroke=1)
 txt(x-2,123,'D'+str(7-i),6,MUTED,'Mono')
c.setStrokeColor(HexColor(ORANGE));c.setLineWidth(1.5)
p=c.beginPath();p.moveTo(201*M,H-106*M)
for i in range(8):
 x=208+i*10.3;y=115 if i in (1,5) else 106
 p.lineTo((x-4)*M,H-y*M);p.lineTo((x+4)*M,H-y*M)
p.lineTo(293*M,H-106*M);c.drawPath(p)
rect(205,137,84,28,GREEN)
txt(210,140,'DO NOT',19,'#F7F0DF','Mono');txt(210,152,'PANIC',19,'#F7F0DF','Mono')
txt(205,172,'2 张磁卡 / 每卡 8 字节',8)
en(205,178,56,'2 cards / 8 bytes each',7.8)
txt(205,186,'文字 + 编程双模式',8)
en(205,192,56,'TEXT + RUN modes',7.8)
q=qr.QrCodeWidget('https://szdiy.org/');b=q.getBounds();sz=25*M
d=Drawing(sz,sz,transform=[sz/(b[2]-b[0]),0,0,sz/(b[3]-b[1]),0,0]);d.add(q)
rect(264,168,25,25,'#FFFFFF');renderPDF.draw(d,c,264*M,H-193*M)
txt(272,193,'SZDIY',6.5,GREEN,'Mono')
c.linkURL('https://szdiy.org/',(264*M,H-193*M,289*M,H-168*M),relative=0)
c.showPage()
base([100,100,97],['','',''])
c.saveState();c.translate(-100*M,0)
heading(108,'QUICK START / TEXT + RUN','插卡，转动，开始探索')
smallhead(108,39,'文字模式 / TEXT')
para(108,47,84,'插卡即读；短按MODE切模式。顺时针选BYTE0-7，查看HEX和二进制；停转5秒恢复文字。',8)
en(108,61,84,'Insert to read. Tap MODE to switch. Turn clockwise to inspect bytes 0-7 (hex + binary). Idle 5 seconds to return to text.',7.8)
rect(108,82,84,14,'#EAE2CD')
txt(111,84,'P 44 4F 20 4E 4F 54 20 20',7.8,INK,'Mono');txt(111,90,'D 50 41 4E 49 43 20 20 20',7.8,INK,'Mono')
para(108,98,84,'P=程序槽 / PROGRAM；D=数据槽 / DATA。',7.6)
smallhead(108,108,'编程模式 / RUN')
para(108,116,84,'插齐两卡，切至RUN；长按MODE约1秒重跑。',8)
en(108,123,84,'Insert both cards; select RUN. Hold MODE ~1 s to restart. Programs below list P0-7; unused data = 00.',7.8)
for y,title,code,note in [
 (141,'流水灯 / LED chase','40 02 36 61 00 00 00 00','D0=01; OUT: 01 → 02 → … → 80 → 01'),
 (160,'闪烁 / Blink','10 02 33 61 00 00 00 00','DATA=00; OUT: 00 ↔ FF (off / on)'),
 (179,'倒计时 / Countdown','40 02 75 23 61 00 00 00','D0=05; OUT: 5,4,3,2,1,0 → HALT')]:
 txt(108,y,title,9,GREEN);txt(108,y+6,code,8.5,INK,'Mono');txt(108,y+12,note,7.3,MUTED)
c.restoreState()
c.saveState();c.translate(3*M,0)
heading(105,'LAB / FIBONACCI','八字节，算出斐波那契')
para(105,39,84,'相邻两项保存在 A、B：交换，再相加。',8.5)
en(105,46,84,'Keep two neighboring terms in A and B. Swap, then add to get the next term.',8)
table(105,58,84,['地址 PC','HEX','指令 / Instruction'],[
 ['0','40','LDA 0     A ← DATA[0]'],['1','02','OUT A     输出 / Output'],['2','14','SWAP      交换 / Swap A,B'],['3','20','ADD       A ← A+B'],['4','96','JC 6      进位跳转 / If carry'],['5','61','JMP 1     循环 / Loop'],['6','00','HALT      停止 / Stop'],['7','00','HALT      未用 / Unused']],[15,12,57],5.8,7.8)
para(105,113,84,'数据 / DATA：D0=01，D1-7=00。',8.3)
en(105,120,84,'On reset B=0. Load A=1, then output the first term.',8)
smallhead(105,132,'一轮 / One iteration')
rect(105,140,84,16,'#EAE2CD')
txt(108,142,'(A,B): (2,1) → SWAP → (1,2)',8,INK,'Mono')
txt(108,149,'ADD → (3,2) → OUT 3',8,INK,'Mono')
para(105,161,84,'输出 / Output (decimal):<br/>1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233',8.4)
para(105,178,84,'下一项377溢出，JC提前停止；输出保留233。',8)
en(105,185,84,'377 exceeds 255: JC stops before OUT. The last output stays 233, not the wrapped value 121.',7.8)
c.restoreState()
heading(208,'REFERENCE / INSTRUCTION SET','指令集 / Instruction set')
para(208,39,81,'ISA 2.0 = 指令集架构第2版；A/B为8位寄存器。',7.8)
en(208,46,81,'Instruction Set Architecture v2.0. A/B: 8-bit registers. HEX codes; n=0-7. Requires v2 firmware.',7.7)
isa=[
 ['00 / 01','HALT / NOP','停/空 Stop/No-op'],['02 / 03','OUT A / OUT B','输出 Output A/B'],
 ['10 / 11','CLR A / CLR B','清零 Clear A/B'],['12 / 13','MOV A,B / MOV B,A','A←B / B←A'],['14','SWAP','交换 Swap A,B'],
 ['20 / 21','ADD / SUB','A←A+B / A-B'],['22 / 23','INC A / DEC A','A←A+1 / A-1'],['24 / 25','INC B / DEC B','B←B+1 / B-1'],
 ['26','CMP','比较 Compare A,B'],['30 / 31','AND / OR','A←A AND/OR B'],['32 / 33','XOR / NOT','A←A XOR B / NOT A'],
 ['34 / 35','SHL / SHR','移位 Shift A L/R'],['36 / 37','ROL / ROR','循环 Rotate A L/R'],
 ['4n / 5n','LDA n / LDB n','A/B←DATA[n]'],['6n','JMP n','跳转 Jump to n'],['7n / 8n','JAZ n / JBZ n','if A=0 / B=0'],
 ['9n / An','JC n / JNC n','if C=1 / C=0'],['Bn','JE n','if CMP: A=B'],['Cn / Dn','JLT n / JGT n','if CMP: A<B / A>B']]
table(208,62,81,['HEX','指令 / Instruction','作用 / Effect'],isa,[15,33,33],5.2,6.9)
para(208,169,81,'低8位保留；C=进位/无借位。条件跳转到n。比较跳转前须CMP；P7未跳转则END。',7.5)
en(208,181,81,'8-bit wrap. C = carry/no borrow; only arithmetic and shifts update C. Only CMP updates comparison. Compare before JE/JLT/JGT. Fall past P7: END. Other codes: invalid.',7.2)
c.save()
print(ROOT/'CoreWeave_MakerFaire_Retro_Bilingual.pdf')
