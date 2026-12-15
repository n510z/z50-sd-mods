import test_pixels as t,xm
from test_pixels import struct,json,D,SD,DBG,OSD,PANEL,LCD,RX,RAM,UC_HOOK_CODE,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_R0,sha256,fw
t.load();t.toggle(True)
c,u=t.c,t.u
store=0xc1f94b84
c.map(store,4096)
c.map(0xc1817000,4096)
def hook(u,pc,n,_):
 a,b=[u.reg_read(UC_ARM_REG_R0+i) for i in range(2)]
 if pc==0x101acc96:sample.append([c.read_word(store),c.read_word(store+4)])
 if pc==0x10214634:events.append(bytes(u.mem_read(b,60)))
 u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for k in (0x101acc96,0x10214634,0x1021472a):
 u.hook_add(UC_HOOK_CODE,hook,begin=k,end=k)
class Cam:
 def read(self,op,p):
  a=RAM+0x9000
  c.write(a,struct.pack('<IHHI5I',32,1,op,65,*p))
  assert c.call(c.read_word(0x11388028),(0,a))==1
  assert c.call(c.read_word(0x1138802c),(0,a),limit=300000)==1
  return t.sent.pop(),(0x2001,t.responses.pop())
cam=Cam()
rows={}
for i,k in enumerate(xm.KEYS):
 sample=[]
 c.word(store,512);c.word(store+4,0)
 t.keys[:]=[0]
 assert xm.request(cam,7,i)[0][4]==3
 w=0 if i<4 else 1
 mask=[16,32,64,128,1,2,32768,1024][i]
 down=[512,0];down[w]|=mask
 assert sample==[down,[512,0]],sample
 rows[k]=sample
for addr,val in [(0xc1f94e8c,0x53495054),(0xc1f9501c,720),(0xc1f95020,480),(0xc1f95018,31)]:c.word(addr,val)
events=[]
for x,y in [(0,0),(719,479),(360,240)]:
 assert xm.request(cam,9,x+(y<<16))[0][4]==3
 for e,flag in zip(events[-2:],(1,0)):
  assert e[8]==e[11]==flag and e[9]==1
  assert struct.unpack_from('<HH',e,0x12)==struct.unpack_from('<HH',e,0x28)==(x,y)
for xy in [720,480<<16,0xffffffff]:assert xm.request(cam,9,xy)[0][4]==0
assert len(events)==6 and c.read_word(0xc1f95018)==34
(D/'report/inputs.json').write_text(json.dumps(dict(sha256=sha256(fw).hexdigest(),passed=True,physical=False,keys=rows,touch=[e.hex() for e in events]),indent=2))
print(rows)
