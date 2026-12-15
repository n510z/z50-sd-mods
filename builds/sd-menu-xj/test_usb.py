"""Check the complete read-only XJ response handler on synthetic inputs."""
from test_menu_play import D,fw,sha256,json,struct
from test_xb import Context,RAM
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
from log_xj import TAG
c=Context(fw)
u=c.u
fn=c.read_word(0x11387ff0)
assert fn==0x11e1f485
response=[]
def answer(u,pc,n,_):
 a,b,k,p=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
 if pc==0x1041998a:
  assert (a,b,k)==(RAM,0x2001,5)
  response.append(list(struct.unpack('<5I',u.mem_read(p,20))))
 else:response.append('default')
 u.reg_write(UC_ARM_REG_R0,0)
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for pc in (0x1041998a,0x1053d676):u.hook_add(UC_HOOK_CODE,answer,begin=pc,end=pc)
addrs=[0xd0395ec0,0xd0395ec4,0xd038eae0,0xd038eaec,0xc261ee28,0xc261ee70,0xc261ee74,0xc1f1dbe4+104*45+8,0xc1816a40,0xc24dfb0c,0xc18c0650,0xc233f2e8,0xc180a808,0xc180a80c,0xc18fae0c,0xd038eae4,0xc18db680,0xc18dba20,0xc18dba34,0xc18dba44,0xc261ee2c,0xc261ee30,0xc18dbb40,0xc18dbb50,0xc18dba30,0xc18dba40,0xc1f1dbe4+104*29+8,0xc1f1dbe4+104*27+8]
for i,a in enumerate(addrs):
 c.map(a,4)
 c.word(a,100+i)
def send(k,tag=TAG):
 msg=struct.pack('<IHHI5I',32,1,0x94fd,1,0xfeed,k,tag,0,0)
 c.write(RAM,msg)
 assert c.call(fn,(19,RAM,23,24))==0
 assert bytes(u.mem_read(RAM,len(msg)))==msg
 assert [c.read_word(a) for a in addrs]==list(range(100,128))
 return response.pop()
c.map(0xc24df5f4,4)
for mode in (0,1):
 c.word(0xc24df5f4,mode)
 assert send(0)[:4]==[0x2001,TAG,1,mode]
 for k in range(8,15):
  result=send(k)
  assert result==([0x2001]+list(range(100+(k-8)*4,104+(k-8)*4)) if mode else [0xa001,0,0,0,0]),result
 assert send(15)==[0x201d,0,0,0,0]
 assert send(8,123)=='default'
(D/'report/usb-handler.json').write_text(json.dumps(dict(sha256=sha256(fw).hexdigest(),pages=[8,9,10,11,12,13,14],photo_refused=True,unknown_refused=True,unchanged=True,physical=False,passed=True),indent=2))
print('USB fixed views passed')
