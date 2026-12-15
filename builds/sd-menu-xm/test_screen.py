"""Unicorn test, actual XM data path, modeled LCD and transport."""
import test_pixels as t
from test_pixels import struct,json,D,SD,DBG,OSD,PANEL,LCD,RX,RAM,UC_HOOK_CODE,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_R0,sha256,fw
import numpy as np,av,xm
t.load()
c,u=t.c,t.u
report=dict(sha256=sha256(fw).hexdigest(),physical=False)
class Cam:
 def read(self,op,p):
  assert op==0x94ff
  a=RAM+0x9000
  c.write(a,struct.pack('<IHHI5I',32,1,op,65,*p))
  data=b''
  if c.call(c.read_word(0x11388028),(0,a)):
   if c.call(c.read_word(0x1138802c),(0,a),limit=300000):
    data=t.sent.pop()
  if not data:print('denied',p[2:4])
  return data,(0x2001,t.responses.pop())
cam=Cam()
def deny(cmd,i=0):
 try:xm.request(cam,cmd,i)
 except RuntimeError:return
 raise AssertionError('accepted invalid request')
deny(2)
t.toggle(True)
assert xm.journal(cam)['total']==0
for a in (0xc18c0000,0xc233f000,0xc180a000,0xd038e000):c.map(a,4096)
assert xm.request(cam,8,99)[0][9]==99
for i in range(46):
 c.word(0xc18c0650,i)
 c.call(0x11e1595c,(i,1))
log=xm.journal(cam)
assert [v['pending'] for v in log['events']]==list(range(14,46))
assert all(v['marker']==99 for v in log['events'])
report['wrap']=[v['n'] for v in log['events']]
deny(7,8);deny(10);deny(3,20);deny(5,40)
c.word(0xc1816a40,1);deny(2);deny(7,5);deny(9);c.word(0xc1816a40,0)
# A real local movie, a synthetic OSD gradient and hardware-like padding.
with av.open(str(D.parent/'sd-menu-xf/report/play-20261215-235524/camera.mov')) as mov:
 pic=t.nv(next(mov.decode(video=0)),720,480)
rng=np.random.default_rng(44)
layers=[pic[:345600],pic[345600:],rng.bytes(691200),bytes(345600)]
for i,(addr,reg,w,h) in enumerate([(PANEL,0x240,720,480),(PANEL+345600+65536,0x250,720,240),(OSD,0x2500,1440,480),(OSD+0xb0000,0x2540,720,480)]):
 pitch=w+(48 if w==720 else 32)
 if i==1:c.word(LCD+0x220,addr)
 c.word(LCD+reg,pitch)
 raw=np.full((h,pitch),0xac,np.uint8)
 raw[:,:w]=np.frombuffer(layers[i],np.uint8).reshape(h,w)
 c.write(addr,raw.tobytes())
image,received,stats=xm.capture(cam)
assert received==layers
assert image.tobytes()==xm.video(pic,0,720,480,True).tobytes()
image.save(D/'report/screen-720x480.png')
report['lcd']=dict(width=720,height=480,tiles=stats['tiles'],bytes=sum(map(len,layers)),all_bytes_equal=True)
c.word(LCD+0x240,0);deny(3)
c.word(LCD+0x2500,1440);c.word(LCD+0x2540,720)

files={}
def storage(u,pc,n,_):
 a,b,d,e=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
 ret=0
 if pc==0x10036174:c.word(a+4,0xABCDEF)
 elif pc==0x102e3642:
  assert bytes(u.mem_read(b,16)).split(b'\x00')[0]==b'A:\\XMABCDEF.LOG'
 elif pc==0x102e3646:
  if b==0:ret=0x04390080 if files else 0
  else:
   assert b==0x301 and not files
   ret=0x04390080;c.word(a+8,13)
 elif pc==0x102924fa:
  assert a==13 and d==2176 and not files
  files['trace']=bytes(u.mem_read(b,d));c.word(e,d)
 u.reg_write(UC_ARM_REG_R0,ret);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for pc in [0x10036174,0x102e3642,0x102e3646,0x102924fa,0x102e36d2]:
 u.hook_add(UC_HOOK_CODE,storage,begin=pc,end=pc)
for _ in range(2):
 t.keys[:]=[0,0x400,0,0x8000]
 assert c.call(t.entry,(0x11e17aac,0,0),limit=6000000)==0
 assert xm.decode_log(files['trace'])==log
 c.word(t.KEY+4,0)
report['sd_mock']=dict(bytes=len(files['trace']),equals_USB=True,existing_preserved=True)
t.toggle(False);deny(2)
assert not any(u.mem_read(DBG,0x5000))
report['passed']=True
(D/'report/xm-screen.json').write_text(json.dumps(report,indent=2))
print(report)

