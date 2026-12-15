"""Offline. Execute the stock PTP 920A checks, request, response builder and part of the recorder in XM."""
from pathlib import Path
import struct,hashlib,json
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R0,UC_ARM_REG_R1 as R1,UC_ARM_REG_LR as LR,UC_ARM_REG_PC as PC,UC_ARM_REG_SP as SP
D=Path(__file__).resolve().parent
out=D/'report'
fw=(D/'out/EG1630XM.BIN').read_bytes()
digest=hashlib.sha256(fw).hexdigest()
assert digest==json.loads((D/'out/EG1630XM.json').read_bytes())['sha256']
base=0x10020000
op=struct.unpack_from('<7I',fw,0x11387d08-base)
assert (op[0],op[4],op[5])==(0x920a,0x1034670f,0x10346763)
ram=0x20000000
reply=ram+0x200
end=ram+0x400
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
for addr,n in ((base,0x1e00000),(ram,0x10000),(0xc18e9000,4096),(0xc18c0000,4096),(0xc2923000,4096)):
 u.mem_map(addr,n)
u.mem_write(base,fw)
for a in (0xd0395000,0xd038e000,0xc1816000,0xc24df000,0xc233f000,0xc180a000):
 u.mem_map(a,4096)
sd=0xc3100000
dbg=sd+0x10000
u.mem_map(sd,0x20000)
def write(a,*args):u.mem_write(a,struct.pack('<%dI'%len(args),*args))
write(0xd0395ef0,0x314d4453,sd)
write(sd,0x314d4453)
write(sd+0x1680,0x314b5850,dbg,0)
write(dbg,0x314b5850,0,0,sd+0x1680,0x31544d58)
write(0xc24df5f4,1)
write(0xd0395ec4,0x3154474f)
write(0xd038eaec,0x33475657)

u.mem_write(ram+8,struct.pack('<I',123))
def run(case):
 write(dbg+20,0)
 u.mem_write(reply,bytes(32))
 u.mem_write(0xc18c0e22,bytes([case.get('completion',0)]))
 ret={0x10335542:1,0x103097ba:1,0x1034fb54:case.get('prohibit',0),0x1041928a:0,0x1030983c:0,
      0x10346122:0,0x103457d8:0,0x103456da:0,0x10345804:case.get('wait1',0),
      0x101f821e:case.get('busy',0),0x101f81c2:case.get('mode',2),0x101f8206:0,
      0x101f5e78:case.get('submit',0),0x101731ca:case.get('wait2',1),0x10173186:0,
      0x1005f31c:0,0x10309904:12345,0x103457c8:0,0x1030cd76:reply,0x103099d6:0,0x10419866:0}
 info={'simulated':case,'calls':[]}
 def step(u,pc,size,_):
  if pc==0x1034677c:info['start_result']=u.reg_read(R0)
  if pc in ret:
   info['calls'].append(hex(pc))
   u.reg_write(R0,ret[pc])
   u.reg_write(PC,u.reg_read(LR))
 h=u.hook_add(UC_HOOK_CODE,step)
 try:
  for f in op[4:6]:
   u.reg_write(R1,ram)
   u.reg_write(SP,ram+0xff00)
   u.reg_write(LR,end|1)
   u.emu_start(f,end,count=10000)
   assert u.reg_read(PC)==end and u.reg_read(SP)==ram+0xff00
   if not u.reg_read(R0):break
 finally:u.hook_del(h)
 pkt=bytes(u.mem_read(reply,32))
 n,kind,rc,tid=struct.unpack_from('<IHHI',pkt)
 assert kind==3 and tid==123 and n in (12,16)
 info.update(code=hex(rc),length=n,params=list(struct.unpack_from('<%dI'%((n-12)//4),pkt,12)),packet=pkt[:n].hex())
 cnt=int.from_bytes(u.mem_read(dbg+20,4),'little')
 info['events']=[struct.unpack('<16I',u.mem_read(dbg+0x4600+64*i,64)) for i in range(cnt)]
 return info
rows={}
for label,case in [('prohibit',{'prohibit':1}),('busy',{'busy':1}),('mode',{'mode':1}),('submit',{'submit':7}),('no_event',{'wait2':0}),('rejected',{'completion':30}),('success',{}),('wait1_nonzero',{'wait1':1})]:
 r=rows[label]=run(case)
 print(label,r.get('start_result'),r['code'],r['params'],[(v[1],v[2]) for v in r['events']])
 assert [v[1] for v in r['events']]==([1] if label=='prohibit' else [1,2,6]+([] if label in ('busy','mode') else [4] if label=='submit' else [4,5])+[3])
 assert (r['code'],r['params'])==(('0x2001',[12345]) if label in ('success','wait1_nonzero') else ('0xa004',[] if label=='prohibit' else [0]))
(out/'ptp-paths.json').write_text(json.dumps(dict(sha256=digest,physical=False,scope='Unicorn, mocked device state, OS waits, message submission, event results and transport. Packet before WPD.',cases=rows),indent=2))
