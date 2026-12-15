from pathlib import Path
import sys,json,struct,inspect,hashlib
D=Path(__file__).resolve().parent
XM=D.parent/'sd-menu-xm'
sys.path.insert(0,str(XM))
from test_menu_play import lab,FRAME,Test
path=D/'out/EG1630XQ.BIN'
fw=path.read_bytes()
lab.build.EG=path
m,mount=lab.prepare(False)
m.u.mem_write(0x11e13000,fw[0x11e13000-0x10020000:])
for n in ('MOD01.Z50','OG30.LAB'):m.files['A:\\'+n]=(XM/'out'/n).read_bytes()
print(hex(m.word(0x11e144a6)),fw[0x11e144a6-0x10020000:0x11e144aa-0x10020000].hex())
menu=list(mount(FRAME).items())
lab.og(m,{})
print(menu)
print(hex(m.word(0xd0395ef4)))
print('result',m.call(menu[1][1]),m.sets[-2:])
s=m.word(0xd0395ef4)
print('s',hex(s),hex(m.word(s+0x1698)))
print(inspect.getsource(m.word))

from unicorn import UcError
from unicorn.arm_const import UC_ARM_REG_R6,UC_ARM_REG_R8
rows=[json.loads(line) for line in (XM/'report/play-20261216-091727/xm-og30/session-092435.jsonl').read_text().splitlines()[:3]]
physical=json.loads((D.parent/'sd-menu-xp/report/XP-usb-movies.json').read_bytes())
keys='request active tall map imp ring preview capacity rec error pending depth encoded avc1 sensor_word guard deferred busy1b wait1c wait1d pool1c pool1d busy2d busy2e busy1c busy1d capacity1d capacity1b'.split()
addr=dict(zip(keys,struct.unpack_from('<28I',fw,0x11e192a8-0x10020000)))
def ensure(a):
 try:m.word(a)
 except UcError:m.u.mem_map(a&~4095,4096)
for a in [*addr.values(),0xc261ef00,0xc202dd38,0xc24e96fc,0xc24e9700,0xc24e9704]:ensure(a)
def feed(r):
 for k,a in addr.items():m.word(a,r[k])
 mid=r['sensor_word']&255==6
 m.word(0xc261ef00,2 if mid else 3)
 m.word(0xc24e96fc,1 if mid else 2)
 m.word(0xc24e9700,4);m.word(0xc24e9704,0)
def tick():return m.call(0x11e145c4,s)
def display(v):
 m.u.reg_write(UC_ARM_REG_R6,v)
 m.call(0x11e18d60,end=0x11e1fa36)
 return bytes(m.u.mem_read(m.u.reg_read(UC_ARM_REG_R8),11))
feed(rows[1])
assert display(31)==b'OG30 WAIT  '
for i in range(128):assert tick()==31
assert m.sets==[(1,4,0)]
print('before',m.word(s+0x1698),m.word(s+0x169c))
assert tick()==31
print('after',m.sets)
assert m.sets[-1]==(2,4,0)
feed(physical)
for i in range(128):assert tick()==31
assert tick()==30 and m.word(s+0x1698)==0 and display(30)==b'XQ 2160 30P'
print('OK')
def pick(i):
 j=len(m.sets)
 m.call(menu[i][1])
 actions=m.sets[j:]
 assert actions==([(1,4,0)] if i==1 else [(1,5,0),(2,5,0)]),actions
 assert m.word(s+0x1698)==(1 if i==1 else 0)
 return actions
for idx in [0,1,2,1,0,1,2]:
 pick(idx)
 if idx!=1:
  assert m.word(0xd038eae8)==(0x39303457 if idx==2 else 0)
  assert m.word(0xd038eae0)==0x3532474f
print('three profiles ok')
pick(1);feed(rows[1])
results={}
for key in ('imp','preview','capacity','pool1c','pool1d','busy2e','busy1d','wait1d','capacity1d','map','rec','error','active','request','sensor_word','tall','deferred'):
 feed(rows[0]);pick(1);feed(rows[1])
 m.word(addr[key],m.word(addr[key])^1)
 j=len(m.sets)
 for k in range(258):tick()
 assert not m.word(s+0x1698) and len(m.sets)==j,key
 results[key]='no final request'
print('blocked',len(results))
feed(rows[0]);pick(1);feed(rows[1])
for k in range(127):tick()
j=len(m.sets)
m.word(addr['busy1d'],1);tick()
m.word(addr['busy1d'],0)
for k in range(12):tick()
assert len(m.sets)==j
tick()
assert len(m.sets)==j+1 and m.sets[-1]==(2,4,0)
feed(rows[0])
for k in range(260):tick()
assert display(30)==b'OG30 WAIT  ' and not m.word(s+0x1698)
assert len(m.sets)==j+1
print('stale layout rejected')
feed(rows[0]);pick(1);feed(rows[1])
for k in range(128):tick()
pick(0);j=len(m.sets)
for k in range(268):tick()
assert len(m.sets)==j
print('no late callback')
import test_menu_play as play
play.fw=fw
play.play()
(D/'report/tests.json').write_text(json.dumps(dict(sha256=hashlib.sha256(fw).hexdigest(),physical=False,menu=[x[0] for x in menu],simulated_layout_and_os=True,wait_ticks=129,negative=results,preempted=True,stale_rejected=True,player=play.report['play']),indent=2))
