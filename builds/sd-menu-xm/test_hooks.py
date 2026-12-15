"""Compare displaced ARM instructions with XL. Hooks enabled and disabled."""
from pathlib import Path
import struct,json,hashlib
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
d=Path(__file__).resolve().parent
meta=json.loads((d/'out/EG1630XM.json').read_bytes())
def machine(tag):
 f=(d.parent/f'sd-menu-{tag}/out/EG1630{tag.upper()}.BIN').read_bytes()
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0x10020000,0x1e00000);u.mem_write(0x10020000,f)
 u.mem_map(0xc0000000,0x10000000)
 u.mem_map(0xd0380000,0x20000)
 return u
xl,xm=machine('xl'),machine('xm')
def arm(u,idx,item,on,ret):
 pc=int(item['site'],16);resume=int(item['resume'],16)
 regs=[UC_ARM_REG_R0+i for i in range(13)]+[UC_ARM_REG_SP,UC_ARM_REG_LR]
 def put(a,*vals):u.mem_write(a,struct.pack('<%dI'%len(vals),*vals))
 ctl=0xc3000000;buf=ctl+0x2000
 put(0xd0395ef0,0x314d4453,ctl)
 put(ctl,0x314d4453);put(ctl+0x1680,0x314b5850,buf if on else 0,0)
 put(buf,0x314b5850,0,0,ctl+0x1680,0x31544d58,0,0)
 put(0xc24df5f4,1)
 for i,r in enumerate(regs):u.reg_write(r,0x22222000+i)
 sp=0xc2f00000
 u.mem_write(sp-256,bytes(512))
 u.reg_write(UC_ARM_REG_SP,sp)
 u.reg_write(UC_ARM_REG_LR,0x11111111)
 u.reg_write(UC_ARM_REG_CPSR,0x600001f3)
 calls=[];hooks=[]
 def sink(u,pc,n,_):
  calls.append((pc,[u.reg_read(i) for i in regs[:4]]))
  u.reg_write(UC_ARM_REG_R0,ret)
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 for a in (0x1032c280,0x10346134,0x101f7134,0x101f5e78,0x101731ca,0x101f821e,0x10172e60,0x10277276):
  if a!=pc:hooks.append(u.hook_add(UC_HOOK_CODE,sink,begin=a,end=a))
 if idx==1 and not ret:resume=0x1034673c
 u.emu_start(pc|1,resume,count=2000)
 for h in hooks:u.hook_del(h)
 assert u.reg_read(UC_ARM_REG_PC)==resume,(idx,hex(u.reg_read(UC_ARM_REG_PC)))
 if u==xm:
  assert int.from_bytes(u.mem_read(buf+20,4),'little')==int(on)
  if on:assert int.from_bytes(u.mem_read(buf+0x4604,4),'little')==idx
  assert int.from_bytes(u.mem_read(ctl+0x1688,4),'little')==0
 # Compare live arguments/saved registers, stack, call targets and relevant branch flags.
 # r12 and LR are caller-saved across BL. No instruction consumes the old flags at the other sites.
 start=u.reg_read(UC_ARM_REG_SP)
 # Only compare initialized stack words. Ignore local space reserved by SUB SP.
 saved=start+{9:20,10:112,11:36,13:92}.get(idx,0)
 return dict(calls=calls,regs=[u.reg_read(i) for i in regs[:12]]+[start],stack=bytes(u.mem_read(saved,sp+16-saved)).hex(),Z=(u.reg_read(UC_ARM_REG_CPSR)>>30)&1 if idx==4 else None)
rows=[]
for key,row in meta['events'].items():
 for on in (False,True):
  for ret in (0,1,30):
   a,b=[arm(m,int(key),row,on,ret) for m in (xl,xm)]
   assert a==b,(key,on,ret,{k:[a[k],b[k]] for k in a if a[k]!=b[k]})
   rows.append([key,on,ret])
print('matches',len(rows))
(d/'report/hooks.json').write_text(json.dumps(dict(passed=True,sha256=meta['sha256'],cases=rows),indent=2))
