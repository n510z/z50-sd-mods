from rig import *
from unicorn.arm_const import *
fw,m,menu,s,addr=rig(D/'out/EG1630XV.BIN')
feed,tick,display,pick=tools(m,menu,s,addr)
bad=json.loads((D.parent/'sd-menu-xu/report/usb-20261216-125722.json').read_text())
out=dict(sha256=hashlib.sha256(fw).hexdigest(),physical=False,states=[],bad={},rejected={})
m.on_wait=None
def run_worker(n):
 for _ in range(n):
  for reg,val in [(UC_ARM_REG_R4,s),(UC_ARM_REG_R7,0x11e17a00),(UC_ARM_REG_R8,s+0x1000)]:
   m.u.reg_write(reg,val)
  m.call(0x11e16dd4,end=0x11e16d7a)
def readback(name):
 row=dict(event=name,target=m.word(s+0x168c),phase=hex(m.word(s+0x1698)),reason=m.word(s+0x1690),generation=m.word(s+0x1694),last=m.sets[-1])
 out['states'].append(row)
 return row
assert not m.word(s+0xee8)
for i in (1,0,2,0,1):
 pick(i)
 readback('select')
 assert tick()==0
 if i!=1:
  feed(bad)
  n=len(m.sets)
  run_worker(50)
  assert len(m.sets)==n
  readback('mixed-camera-log')
 tall=0 if i==1 else 0x3532474f
 feed(xqcam,tall=tall)
 run_worker(1)
 assert m.sets[-1]==(2,4 if i==1 else 5,0)
 readback('second command')
 feed(physical if i==1 else rows[0],tall=tall)
 run_worker(1)
 assert not m.word(s+0x1698)
 readback('ready')
 for k in ('rec','error','busy1b','wait1c','wait1d','busy2d','busy2e','busy1c','busy1d','deferred'):
  a=addr[k]
  val=m.word(a)
  m.word(a,1)
  assert tick()==(30 if i==1 else 25)
  m.word(a,val)
# Same mode after success needs zero commands. Then start from another mode.
pos=len(m.sets)
m.call(menu[1][1])
assert len(m.sets)==pos and tick()==30
pick(2)
# Verify every readiness constraint at the exact sample that would commit.
for k in ('imp','ring','preview','capacity','pool1c','pool1d','capacity1d','capacity1b','map','deferred','rec','error','active','request','sensor_word','tall','busy1b','busy1c','busy1d','busy2d','busy2e','wait1c','wait1d','guard','prm','prep','layout','fps','resolution','wide','movie'):
 feed(physical);pick(1);feed(xqcam)
 n=len(m.sets)
 assert tick()==0
 a=dict(addr,prm=0xd038c000,layout=0xc261ef00,prep=0xc18c0609,fps=0xc24e9700,resolution=0xc24e96fc,wide=0xd038eae8,movie=0xc24df5f4)[k]
 val=m.word(a)
 m.word(a,dict(prm=0x314d5250,guard=0x52353247).get(k,val^1))
 assert tick()==0 and len(m.sets)==n and m.word(s+0x1690),k
 out['rejected'][k]=m.word(s+0x1690)
 m.word(a,val)
 assert tick()==0 and len(m.sets)==n
 assert tick()==0 and len(m.sets)==n+1
# Reject the recorded mixed layout even if the second property arrived.
feed(physical)
pick(0)
feed(xqcam,tall=0x3532474f)
run_worker(1)
feed(bad)
run_worker(260)
assert display(31)==b'OG RETRY   '
out['bad']=readback('incorrect final layout')
assert out['bad']['reason']==6
# Deliver the hardware state at the next sleep callback after each command.
# These are requested sleep intervals in a model, not measured camera latency.
out['timing']=[]
for i in (1,0,2,1):
 pick(i)
 n=len(m.sets)
 schedule=[]
 def advance(m,j):
  final=len(m.sets)>n
  tall=0 if i==1 else 0x3532474f
  feed((physical if i==1 else rows[0]) if final else xqcam,tall=tall)
  schedule.append([m.waits[-1],m.word(s+0x1698),len(m.sets)-n])
 m.on_wait=advance
 run_worker(1)
 assert not m.word(s+0x1698) and len(m.sets)==n+1
 assert tick()==(30 if i==1 else 25)
 assert sum(a[0] for a in schedule)==32 and max(a[0] for a in schedule)<=6
 out['timing'].append(dict(mode=menu[i][0],requested_ms_phase_commands=schedule))
 m.on_wait=None
print('worker' ,len(out['states']),'cases',len(out['rejected']))
(D/'report/worker.json').write_text(json.dumps(out,indent=1))

