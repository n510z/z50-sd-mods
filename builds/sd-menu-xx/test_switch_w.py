# XW four-profile switch test: the XV suite with the kit MOD01 (row 3 = OG25:72/61, 16:9 crop, target 6).
# Every ordered pair of the four rows, including WIDE OG <-> WIDE 16:9, must rebuild through Full HD.
from rig import *
from player import Test
from hashlib import sha256
from test_xb import RAM,SP
sys.path.extend([str(D/'../../emulator/emulator'),str(D.parent/'s174-tools')])
from recording_lab import RecordingLab,MODES
from s229_frect import fields
from unicorn.arm_const import *
from unicorn import UC_HOOK_CODE
old='--xu' in sys.argv
path=D.parent/'sd-menu-xu/out/EG1630XU.BIN' if old else D/'out/EG1630XX.BIN'
fw,m,menu,s,addr=rig(path,D/'kit/MODS/MENU/MOD01.Z50')
assert [x[0] for x in menu][-2:]==['OG 4096x2304 TAG','16x9 4096x2304 25p'],[x[0] for x in menu]
feed,tick,display,_=tools(m,menu,s,addr)
B=0x10020000
def unpack(img,a,n):return struct.unpack_from('<%dI'%n,img,a-B)
meta=json.loads((XM/'out/EG1630XM.json').read_bytes())
T=0x1136a118
TW=int(meta['table'],16)
TAB=[0x11369cbc,0x11369e30,0x11369fa4,T]
BASES,LAY,FLAG,PM=0xc261edbc,0xc261ef00,0xc18db680,0xc1f1dbe4
COOKIE,TAG=0xd038eaec,0x33475657
REQ,ACT,OG25,WIDE,GUARD=0xd0395ec0,0xd0395ec4,0xd038eae0,0xd038eae8,0xd038eae4
MAGIC=0x3154474f
def records(img,a):
 return {i:unpack(img,p,6) for i,p in enumerate(unpack(img,a,81)) if p}
t=Test.__new__(Test)
rec=RecordingLab(fw)
t.c=c=rec.c
u=c.u
def reg(r):return u.reg_read(r)
def setr(r,v):u.reg_write(r,v)
for a,n in [(LAY-0x200,0x1000),(0xc18db000,0x1000),(0xc24df000,0x1000),(PM,104*81),(0xd0395000,4096),(0xd038c000,0x3000),(0xc18fa000,4096),(0xc18c0000,0x1000),(0xc1816000,0x1000),(0xc233f000,4096),(0xc180a000,4096),(0xc1890000,4096),(0xc24e9000,4096)]:c.map(a,n)
c.word(0xc24df5f4,1)
r0,r1,r2,r3,r4,r5,r6,r7,r8=[UC_ARM_REG_R0+i for i in range(9)]
# Keep the actual 0x10121d4a switch loop. Model region back-end and unrelated services only.
regions={}
busy=set()
ring=[]
def service(u,pc,n,_):
 a,i=reg(r0),reg(r1)
 if pc==0x100e4c88:
  row=struct.unpack('<6I',u.mem_read(a,24))
  assert c.read_word(BASES+i*4)==row[4]
  regions[i]=row
  for off,v in [(4,row[4]),(8,row[1]),(12,row[2])]:c.word(PM+104*i+off,v)
 elif pc==0x100e4d3a:regions.pop(a,None)
 elif pc==0x100e4fb8:ring.append(struct.unpack('<4I',u.mem_read(a,16)))
 setr(r0,int(not (pc==0x100e4ee2 and a in busy)))
 setr(UC_ARM_REG_PC,reg(UC_ARM_REG_LR))
for a in (0x10121c2c,0x10121bc0,0x10121b54,0x10121ae8,0x101216c6,0x10121608,0x10121548,0x101211d4,0x101210ec,0x100e4ee2,0x100e4d3a,0x100e4c88,0x100e4f1e,0x100e4fb8):
 u.hook_add(UC_HOOK_CODE,service,begin=a,end=a)
for k in range(81):
 if any(unpack(fw,tab+4*k,1)[0] for tab in TAB):c.word(0xc18db868+16*k,1)
c.word(LAY,0)
def switch(i,expected):
 c.write(RAM,struct.pack('<III',i,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 assert c.read_word(LAY)==i
 assert c.read_word(FLAG)==0
 assert regions==records(fw,expected),(i,list(regions),[k for k,v in regions.items() if v!=records(fw,expected).get(k)])
switch(2,TAB[2])
switch(3,T)
print('native layout manager passed',flush=True)
def getring(request):
 c.word(RAM+0x100,2)
 ring.clear()
 assert c.call(0x101272aa,(RAM+0x100,request))==1
 assert len(ring)==1
 start,n,slot,count=ring[0]
 assert start==c.read_word(BASES+180) and slot*count==n<=regions[45][1]
 return count
SENSOR=0xc18fae0c
PRM=0xd038c000
PROP=0xc24e96fc
ROW=0xc18fa850
REC=0xc1816a40
PREP=0xc18c0609
gold=fw[0x11e1e384-B:0x11e1e3a4-B]
c.map(s,0x16a0)
c.map(0xc18b2000,0x2000)
for a,oldval,mask,v in fields(4240):c.word(a,oldval)
c.write(ROW,gold)
c.word(SENSOR,5)
c.write(PROP,struct.pack('<III',2,5,0))
c.write(0xd0395ef0,m.u.mem_read(0xd0395ef0,8))
for a in addr.values():c.map(a,4)
def sync():
 for a in [*addr.values(),LAY,WIDE,PRM,PROP,PROP+4,PROP+8]:
  m.word(a,c.read_word(a))
 m.u.mem_write(ROW,bytes(u.mem_read(ROW,32)))
 m.u.mem_write(PREP,bytes(u.mem_read(PREP,1)))
def export():
 for a in [REQ,OG25,WIDE]:c.word(a,m.word(a))
 c.write(s,m.u.mem_read(s,0x16a0))
def state():
 return dict(phase=hex(m.word(s+0x1698)),target=m.word(s+0x168c),reason=m.word(s+0x1690),generation=m.word(s+0x1694),property=list(struct.unpack('<III',u.mem_read(PROP,12))),layout=c.read_word(LAY),wide=hex(c.read_word(WIDE)),prm=hex(c.read_word(PRM)),**{k:c.read_word(a) for k,a in addr.items()})
def snap(event,**extra):
 if event.startswith('select'):
  setr(r5,15)
  t.run(0x11e1f4e8,0x11e1f4f2)
  assert bytes(u.mem_read(SP+0x28,16))==bytes(u.mem_read(s+0x168c,16))
 trace.append(dict(event=event,**state(),**extra))
def pick(i,blocked=False,repeat=False):
 sync()
 pos=len(m.sets)
 m.call(menu[i][1])
 actions=m.sets[pos:]
 export()
 snap('select '+menu[i][0],commands=actions)
 if repeat:
  assert not actions and m.word(s+0x1698)==0 and tick()==(30 if i==1 else 25)
 elif blocked:
  assert not actions
 elif not old:
  assert actions==[(1,4 if i==1 else 5,0)],(i,actions,state())
  assert m.word(s+0x168c)==[3,2,5,6][i]
 return actions
def apply(cmd):
 # Only a delivered change in the size property causes a layout transition.
 resolution,cadence,flag=cmd
 c.write(PROP,struct.pack('<III',*cmd))
 layout=resolution+1
 c.word(SENSOR,6 if layout==2 else 5)
 if c.read_word(LAY)!=layout:
  switch(layout,TAB[2] if layout==2 else TW if c.read_word(REQ)==MAGIC and not c.read_word(OG25) else T)
 if layout==2:t.run(0x11e16714,0x11e15778 if c.read_word(REQ)==MAGIC else 0x11e16760)
 sync()
 snap('apply',cmd=cmd)
def work(n):
 pos=len(m.sets)
 for _ in range(n):rate=tick()
 export()
 result=m.sets[pos:]
 snap('worker',samples=n,rate=rate,commands=result)
 return rate,result
def gate(mode,expected):
 result=rec.start_gate(60000,mode)
 assert result['status']==expected,(result,state())
 snap('gate',native=list(mode),result=expected)
def mid(i):
 assert c.read_word(ACT)==MAGIC
 rate,actions=work(41 if old else 2)
 assert actions==[(2,4 if i==1 else 5,0)],state()
 return actions[0]
def finish(i):
 rate,actions=work(41 if old else 2)
 assert not actions and rate==(30 if i==1 else 25),(rate,state())
 assert display(rate)==[b'OG 2560 25P',b'XU 2160 30P' if old else b'XX 2160 30P',b'OG 4096 TAG',b'4K 16x9 25P'][i]
 assert not m.word(s+0x1698)
def record(i,q=1,negative=False,after=None):
 assert bytes(u.mem_read(ROW,32))==gold
 c.word(RAM+8,0x100)
 c.call(0x11e16af4,(RAM,))
 sync()
 slots=getring(60)
 setr(r4,RAM+0x400)
 t.run(0x10127218,0x10127252)
 pitch=struct.unpack('<HH',u.mem_read(RAM+0x41e,4))
 mode=next(k for k,v in MODES.items() if v==struct.unpack('<II',u.mem_read(PROP,8)))
 result=rec.run(mode,q)
 assert 'mode_record_hex' in result,(rec.faults,result)
 size=struct.unpack_from('<HH',bytes.fromhex(result['mode_record_hex']))
 prm=struct.unpack('<II',u.mem_read(PRM+0xbe0,8))
 snap('start',size=size,slots=slots,pitch=pitch,prm_wh=prm,native=result['native_mode'],verdict=result['verdict'],q=q)
 summary=dict(mode=menu[i][0],size=size,slots=slots,pitch=pitch,prm=prm,native=result['native_mode'],verdict=result['verdict'],q=q)
 print(menu[i][0],size,slots,result['native_mode'],flush=True)
 assert result['verdict']=='unknown_after_start_gate',state()
 if not negative:
  assert slots==[40,60,36,36][i]
  assert pitch==[(3984,2576),(3984,2176),(4240,2320),(4240,2320)][i]
  assert size==[(3840,2560),(3216,2160),(4096,2304),(4096,2304)][i]
  if i!=1:assert size==prm
  assert result['native_mode'][:2]==[0,2 if i==1 else 3]
  for a,orig,mask,v in fields(4240):assert c.read_word(a)==(orig&~mask|v if i in (2,3) else orig)
 c.word(REC,1)
 sync()
 snap('rec')
 before=state()
 pick((i+1)%4,blocked=True)
 assert state()==before
 c.word(REC,0)
 if after is not None:
  assert i!=1 and c.read_word(PRM)==0x314d5250
  flags=(c.read_word(OG25),c.read_word(WIDE))
  pick(after,blocked=True)
  assert m.word(s+0x1698)&0xf00==0x500,state()
  assert work(7)==(0,[]) and flags==(c.read_word(OG25),c.read_word(WIDE))
  gate([0,3,0],'rejected')
 c.word(RAM+8,0)
 c.call(0x11e16af4,(RAM,))
 assert bytes(u.mem_read(ROW,32))==gold and not c.read_word(GUARD) and not c.read_word(PRM)
 for a,orig,mask,v in fields(4240):assert c.read_word(a)==orig
 sync()
 snap('stop')
 runs.append(summary)
trace=[]
runs=[]
def cycle(i,q=1):
 same=not old and runs and runs[-1]['mode']==menu[i][0] and m.word(s+0x168c)==[3,2,5,6][i] and not m.word(s+0x1698)
 actions=pick(i,repeat=same)
 if same:
  record(i,q)
  return
 if not old:gate([0,2,0],'rejected')
 apply(actions[-1])
 if not old:gate([1,2 if i==1 else 3,0],'rejected')
 apply(mid(i))
 if not old:gate([0,2 if i==1 else 3,0],'rejected')
 finish(i)
 record(i,q)
cycle(1)
if old:
 actions=pick(0)
 assert actions==[(1,5,0),(2,5,0)]
 apply(actions[-1])
 mixed=json.loads((D.parent/'sd-menu-xu/report/usb-20261216-125722.json').read_text())
 for key in 'request active tall map imp ring preview capacity pool1c pool1d capacity1d capacity1b'.split():
  assert mixed[key]==state()[key],key
 record(0,negative=True)
 assert runs[-1]['size']==(3840,2160) and runs[-1]['prm']==(0,0)
 # XU also skips the intermediate step between both profiles at 25p.
 assert pick(2)==[(2,5,0)]
else:
 seq=[1,0,2,3,2,1,3,0,3,3,1,1,2,2,0,0,1]
 assert len(set(zip(seq,seq[1:])))==16
 for q in [1,0,2]:
  for i in seq[1:]:cycle(i,q)
 # Repeated REC without touching the menu. Then a STOP that takes seven
 # more worker periods to release the guard; the menu is used in this gap.
 record(1)
 cycle(0)
 record(0,after=2)
 for i,next_i in [(2,1),(1,None)]:
  rate,actions=work(2)
  assert actions==[(1,4 if i==1 else 5,0)],state()
  apply(actions[0]);apply(mid(i));finish(i)
  record(i,after=next_i)
 # New choice one sample before commit, then after commit but before delivery.
 apply(pick(2)[0])
 assert work(1)==(0,[])
 apply(pick(0)[0])
 assert work(1)==(0,[])
 apply(pick(2)[0])
 late=mid(2)
 cmd=pick(1)[0]
 apply(late)
 assert work(44)==(0,[])
 gate([0,3,0],'rejected')
 apply(cmd);apply(mid(1));finish(1);record(1)
 # Delayed old UHD request overtakes the new FHD. Fail closed, let user retry.
 actions=pick(0)
 c.write(PROP,struct.pack('<III',2,5,0))
 sync()
 assert work(1537)==(31,[])
 assert display(31)==b'OG RETRY   ' and m.word(s+0x1698)&0xf00==0x300
 gate([0,3,0],'rejected')
 cycle(0)
 # Delay completion, then deliberately keep FHD after the second command.
 apply(pick(2)[0])
 c.word(FLAG,1);sync()
 assert work(45)==(0,[])
 c.word(FLAG,0);sync()
 assert work(1)==(0,[])
 assert work(1)==(0,[(2,5,0)])
 assert work(1536)==(31,[])
 assert display(31)==b'OG RETRY   '
 gate([1,3,0],'rejected')
 cycle(2)
 # Live layout torn or stale after a completed selection, including lost WIDE.
 for a in [REQ,COOKIE,WIDE,OG25,ACT,LAY,SENSOR,PROP,PROP+4,PROP+8]+[addr[k] for k in ('imp','ring','preview','capacity','pool1c','pool1d','capacity1d','capacity1b')]:
  value=c.read_word(a)
  c.word(a,value^1);sync()
  assert tick()==31,(hex(a),state())
  gate([0,3,0],'rejected')
  c.word(a,value);sync()
  assert tick()==25
 gate([0,2,0],'rejected')
 gate([1,3,0],'rejected')
 c.word(RAM+8,0x100);c.call(0x11e16af4,(RAM,))
 for a in (PRM,PRM+0xbe0,PRM+0xbe4,GUARD):
  value=c.read_word(a)
  c.word(a,value^1);gate([0,3,0],'rejected');c.word(a,value)
 c.word(RAM+8,0);c.call(0x11e16af4,(RAM,))
 sync()
 # Ordinary profile must stay usable, even when it cancels pending work.
 apply(pick(1)[0]);assert work(1)==(0,[])
 pos=len(m.sets)
 m.call(0x11e14400,0,1);export()
 assert not c.read_word(REQ) and not m.word(s+0x1698) and not m.word(s+0x168c)
 assert m.sets[pos:]
 for cmd in m.sets[pos:]:apply(cmd)
 assert work(60)==(0,[])
 for k in MODES:
  result=rec.run(k,1)
  assert result['verdict']=='unknown_after_start_gate',result
  assert struct.unpack_from('<HH',bytes.fromhex(result['mode_record_hex']))==((3840,2160) if k.startswith('4') else (1920,1080))
 snap('stock modes',passed=list(MODES))
 cycle(1)
assert not rec.faults
out=dict(sha256=sha256(fw).hexdigest(),physical=False,services='Unicorn. Native menu and worker, layout selector, ring, guard, recorder config and start check. Simulated property delivery, allocator backend, sensor mode, REC/STOP events and locks. No sensor frames, DMA or MOV writer.',runs=runs,trace=trace)
(D/'report'/('control-xu.json' if old else 'switch.json')).write_text(json.dumps(out,indent=1))
print('OK',len(runs),len(trace))


