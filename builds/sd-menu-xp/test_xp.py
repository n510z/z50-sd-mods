from pathlib import Path
import sys,struct,json,tempfile,shutil
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
import test_pixels as t
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_PC,UC_ARM_REG_LR
from hashlib import sha256
from PIL import Image
import numpy as np
real=t.service
MEM=0xc4000000
XP=D/'out/XPVIEW'
trace=D.parent/'sd-menu-xm/report/play-20261216-091727/xm-og30/session-092435.jsonl'
start,fhd,ready=[json.loads(v) for v in trace.read_text().splitlines()[:3]]
keys='request active tall map imp ring preview capacity rec error pending depth encoded avc1 sensor_word guard deferred busy1b wait1c wait1d pool1c pool1d busy2d busy2e busy1c busy1d capacity1d capacity1b'.split()
addresses=struct.unpack_from('<28I',t.fw,0x11e192a8-0x10020000)
addr=dict(zip(keys,addresses))
def state(row):
 for name,a in addr.items():c.word(a,row[name])
def key(x,y):
 c.word(t.KEY,x);c.word(t.KEY+4,y)
def ret(v):
 u.reg_write(UC_ARM_REG_R0,v);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
def tick(uc,pc,n,param):
 global pos,now,source,path,delay,frame
 a,b,d,e=[uc.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
 if pc==0x10036094:
  now+=a
  if menu:
   key(*menu.pop(0))
  elif a==100:
   delay+=1
   if actions and delay==6 and case!='stuck':
    state(fhd if actions[-1][0]==1 else ready)
    if case=='bad-cap' and len(actions)==2:c.word(addr['capacity'],start['capacity'])
   if case=='interrupted' and delay==12:c.word(addr['error'],1)
   if case=='unstable' and delay==39:c.word(addr['busy2e'],1)
   if case=='unstable' and delay==41:c.word(addr['busy2e'],0)
  elif a==20:
   if not movie:status.append(sha256(u.mem_read(t.OSD+1440*96,1440*32)).hexdigest())
   if case=='pause' and frame==5 and pause:
    key(*pause.pop(0))
   else:key(0,0 if c.read_word(t.KEY+4) else 0x8000)
  elif a==1:
   assert all(u.mem_read(t.OSD+0xb0000,345600)) if frame==1 else True
   if case=='pause' and frame==5:key(0,1)
   elif case=='exit' and frame==3:key(0,0x8000)
   else:key(0,0)
  return ret(0)
 if pc==0x1041e108:
  assert a==0xc1834f78 and d==3
  action=struct.unpack('<3I',u.mem_read(b,12))
  if action[0]==2:assert delay>=41 and c.read_word(addr['capacity'])==fhd['capacity']
  actions.append(action);delay=0
  return ret(0)
 if pc==0x10172348 and a==691200+1088:return ret(MEM)
 if pc==0x10036174:c.word(a,0);c.word(a+4,now);return ret(0)
 if pc==0x102e3642:
  path=bytes(u.mem_read(b,27)).split(b'\0')[0].decode()
  assert path.startswith('A:\\XPVIEW\\')
  return ret(0)
 if pc==0x102e3646:
  if case=='missing':return ret(0)
  source=(XP/path[10:]).read_bytes();pos=0
  if case=='short' and path.endswith('XPV'):source=source[:780000]
  return ret(0x04390080)
 if pc==0x102e37b8:
  assert d<=16384 and MEM<=b<=MEM+691200+1088-d
  part=source[pos:pos+d];pos+=len(part)
  c.write(b,part);c.word(e,len(part));return ret(0x04390080)
 if pc in (0x102e36d2,0x101db080):return ret(0)
 if pc==0x10172fb4 and a==t.OSD and b==MEM+1024:
  assert d==691200
  buf=bytes(u.mem_read(b,d))
  assert buf==source[512+frame*d:512+(frame+1)*d]
  frame+=1
  if frame in (1,3,11,51):
   y=np.frombuffer(buf,np.uint8).reshape(480,360,4)
   yuv=y.repeat(2,axis=1)[:,:,[0,2,3]]
   yuv[:,:,0]=y[:,:,:2].reshape(480,720)
   Image.frombytes('YCbCr',(720,480),yuv.tobytes()).convert('RGB').save(D/f'report/{case}-{frame}.png')
 return real(uc,pc,n,param)
t.service=tick
t.fw=(D.parent/'sd-menu-xn/out/EG1630XN.BIN').read_bytes()
with tempfile.TemporaryDirectory() as td:
 t.D=Path(td);(t.D/'out').mkdir()
 shutil.copyfile(D/'out/PLAYDBG.NKA',t.D/'out/PLAYDBG.NKA')
 t.load()
c=t.c;u=c.u
c.map(MEM,0xb0000)
for a in [*addresses,0xd038eae8,0xd038c000,0xc202dd38]:c.map(a,4)
for a in (0x1041e108,0x10036174,0x102e3642,0x102e3646,0x102e37b8,0x102e36d2,0x101db080):
 u.hook_add(t.UC_HOOK_CODE,tick,begin=a,end=a)
results={}
for case,count in [('good',2),('unstable',2),('stuck',1),('bad-cap',2),('interrupted',1),('already',0),('busy',0),('wrong',0),('preview',0),('exit',0),('pause',0),('og30',0),('short',0),('missing',0)]:
 status=[];pause=[(0,0),(0,1)];actions=[];delay=0;now=0;frame=0;source=b''
 state(ready if case=='already' else start)
 if case=='wrong':c.word(addr['request'],0)
 if case=='busy':c.word(addr['busy1d'],1)
 movie=case in ('preview','short','missing','pause','exit','og30')
 key(0,0)
 menu=[(0,0),(64,0),(0,0),(0,1),(0,0)] if movie else [(0,0),(16,0)]
 if case=='og30':menu[3:3]=[(128,0),(0,0)]
 rc=c.call(t.entry,(0x11e17aac,0,0),limit=30000000)
 print(case,rc,actions,delay,frame,now,flush=True)
 assert rc==0 and len(actions)==count and not c.read_word(addr['rec'])
 if count:assert actions==[(1,4,0),(2,4,0)][:count]
 if case=='good':assert delay==44
 if case=='bad-cap' or case=='stuck':assert delay==80
 if case in ('preview','pause'):assert frame==51 and now<3000
 if case=='pause':assert not pause
 if case=='exit':assert frame==3 and now<1000
 if case=='og30':assert frame==30 and now<1600
 if case=='short':assert frame==1
 if case=='missing':assert frame==0
 assert not any(u.mem_read(t.OSD,691200)) and not any(u.mem_read(t.OSD+0xb0000,345600))
 results[case]=dict(actions=actions,last_delay=delay,frames=frame,ms=now,status=status[-1] if status else '')
good=results['good']['status']
assert good and all((v['status']==good)==(k in ('good','unstable','already')) for k,v in results.items())
(D/'report/xp.json').write_text(json.dumps(dict(module=sha256((D/'out/PLAYDBG.NKA').read_bytes()).hexdigest(),physical=False,scope='XN CPU and relocated module, movie setter backend and SD, LCD, clock, heap and buttons simulated; physical XM layout samples',cases=results),indent=2))

