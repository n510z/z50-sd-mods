from rig import rig,tools,rows,physical
"""Run native LCD submission with the observed three OSD pairs, including its real descriptor validation."""
import json,struct,hashlib
from pathlib import Path
from unicorn.arm_const import *
from test_apps_s140 import STACK
D=Path(__file__).resolve().parent
LCD=0x20144000
def run(rig,tools,rows,physical):
 log={}
 snapshots=json.loads((D.parent/'sd-menu-ws/report/usb-ws-arctic-lv.json').read_text())
 pages=sorted(set(int(x[0]['geometry']['osd_color'],16) for x in snapshots))
 assert len(pages)==3
 for variant in ['XV']:
  path=D.parent/('sd-menu-'+variant.lower())/'out'/('EG1630'+variant+'.BIN')
  fw,m,menu,s,addr=rig(path)
  feed,tick,display,pick=tools(m,menu,s,addr)
  u=m.u
  for a in (0x10370000,0x1036d000,0x1062a000,0xc1809000,0x10267000,0x10268000):
   if not any(lo<=a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(a,4096)
   if a<0x12000000:u.mem_write(a,fw[a-0x10020000:a-0x10020000+4096])
  for p in pages:u.mem_map(p,0x100000)
  ctx=0xc1004000
  layer=ctx+0x100
  m.word(0xc1809030,ctx)
  m.word(ctx,0x143)
  m.word(ctx+4,0x4000)
  m.word(0xc182c574,0)
  m.word(0xd0395ee0,0)
  m.word(LCD+0x2204,0x1e002d0)
  m.word(LCD+0x2200,0x30006)
  stack=STACK+0xe0000
  def submit(p,enabled=1,width=720,gap=0xa8c00,ok=True):
   u.ctl_remove_cache(0x10370700,0x10370900)
   m.word(layer+8,p)
   m.word(stack+0x24,0)
   u.mem_write(stack+0xc,struct.pack('<HHIIHHHHI',width,480,p,p+gap,1440,720,0,0,enabled))
   for i,v in [(4,0),(5,ctx+0x200),(6,0xc1809030),(7,ctx+0x300),(8,layer),(9,2),(10,0),(11,ctx+0x400)]:
    u.reg_write(UC_ARM_REG_R0+i,v)
   # Nikon's own color MMIO write, followed by the unmodified descriptor validator.
   assert m.call(0x10266c08,ctx,2,0,p)==0
   m.call(0x103707ec,ctx,0,0,stack+0xc,end=0x10370808 if ok else 0x103707f4)
   if ok:
    assert m.word(LCD+0x2440)==p and m.word(LCD+0x24c0)==p+gap
    assert m.word(LCD+0x2500)==1440 and m.word(LCD+0x2540)==720
   assert u.reg_read(UC_ARM_REG_R4)==0 and u.reg_read(UC_ARM_REG_R8)==layer
  def full_submit(p):
   # Complete native list, type 0x11, one 720x480 plane and nine inactive entries.
   obj=ctx+0x800
   indices=ctx+0x1000
   ratio=ctx+0x1040
   layout=ctx+0x1800
   m.word(0xc1809044,layout)
   u.mem_write(layout+0x2d2,struct.pack('<14H',720,480,720,480,0,0,720,480,0,0,720,480,0,0))
   u.mem_write(indices,struct.pack('<10I',0,*([10]*9)))
   u.mem_write(ratio,bytes([1]*8))
   m.word(obj,0x11)
   u.mem_write(obj+8,struct.pack('<4I',0,1,p,p+0xa8c00))
   assert m.call(0x10370766,obj,0,indices,ratio)==1
   assert m.word(LCD+0x2440)==p and m.word(LCD+0x24c0)==p+0xa8c00
   assert m.word(LCD+0x2500)==1440 and m.word(LCD+0x2540)==720
  def wipe(p):
   u.mem_write(p+54*1440,bytes(22*1440))
   u.mem_write(p+0xa8c00+54*720,bytes(22*720))
  def read(p):
   return bytes(u.mem_read(p+54*1440,22*1440))+bytes(u.mem_read(p+0xa8c00+54*720,22*720))
  def reference(rate):
   p=pages[0]
   m.word(LCD+0x2440,p)
   m.word(LCD+0x24c0,p+0xa8c00)
   wipe(p)
   assert m.call(0x11e1f9e0,rate)==22
   return read(p)
  modes={}
  clears={}
  for idx in (1,0,2):
   pick(idx)
   feed(rows[1],tall=0 if idx==1 else 0x3532474f)
   for _ in range(2):tick()
   if idx==1:feed(physical)
   else:feed(rows[0],tall=0x3532474f)
   for _ in range(2):tick()
   rate=tick()
   assert rate==(30 if idx==1 else 25),(idx,rate)
   expected=reference(rate)
   name=['OG 2560 25P',variant+' 2160 30P','4K 4096 25P'][idx]
   hits=0
   for i,p in enumerate(pages*4):
    m.word(addr['rec'],i%2)
    wipe(p)
    full_submit(p)
    hits+=int(read(p)==expected)
    assert not m.word(s+0x1698)
   print(variant,name,hits,flush=True)
   assert hits==(12 if variant=='XV' else 0)
   modes[name]=dict(matches=hits,submissions=12,hash=hashlib.sha256(expected).hexdigest())
   # Clear after the native submission but before the next worker tick.
   # Test both real wake budgets and ensure the menu transition is untouched.
   m.word(addr['rec'],0)
   if variant=='XV':
    for budget in (32,70):
     p=pages[1]
     full_submit(p)
     waits=[]
     def wait_hook(_m,n):
      waits.append(_m.waits[-1])
      if len(waits)==1:wipe(p)
      else:assert read(p)==expected
     m.on_wait=wait_hook
     before=len(m.sets)
     for reg,val in [(UC_ARM_REG_R4,s),(UC_ARM_REG_R7,0x11e17a00)]:u.reg_write(reg,val)
     m.call(0x11e16e0e,budget,end=0x11e16d7a)
     assert sum(waits)==budget and max(waits)<=6 and len(waits)>1,waits
     assert read(p)==expected and len(m.sets)==before
     clears[name+str(budget)]=waits
     m.on_wait=m.script
  assert len(modes)==3 and len({x['hash'] for x in modes.values()})==3
  if variant=='XV':
   p=pages[2]
   for args in [dict(enabled=0),dict(width=704),dict(gap=0xaa000),dict(width=0,ok=False)]:
    wipe(p)
    submit(p,**args)
    assert not any(read(p)),args
   for key,val in [(0xc182c574,1),(0xc24df5f4,0),(0xd0395ee0,0x314e5552)]:
    old=m.word(key)
    m.word(key,val)
    wipe(p)
    submit(p)
    assert not any(read(p)),key
    m.word(key,old)
   wipe(p)
   q=p+0xa8c00+60*720+32
   u.mem_write(q,b'\xff\xff')
   submit(p)
   assert bytes(u.mem_read(q,2))==b'\xff\xff' and any(read(p)[:22*1440])
   pick(1)
   feed(rows[1])
   pending=bytes(len(read(p)))
   assert tick()==0
   m.word(LCD+0x2440,p)
   m.word(LCD+0x24c0,p+0xa8c00)
   wipe(p)
   m.call(0x11e1f9e0,25)
   assert any(read(p)[22*1440:])
   m.call(0x11e1f9e0,0)
   print('after clear',sum(x!=0 for x in read(p)[:22*1440]),sum(x!=0 for x in read(p)[22*1440:]))
   assert not any(read(p)[22*1440:])

   before=m.word(s+0x1698)
   n=len(m.sets)
   for p in pages:
    wipe(p)
    submit(p)
    assert read(p)==pending and m.word(s+0x1698)==before and len(m.sets)==n
  log[variant]=modes
  if clears:log["post_submit_clear"]=clears
 return dict(sha256=hashlib.sha256(fw).hexdigest(),physical=False,pairs=[hex(p) for p in pages],cleared_before_submit=True,without_periodic_redraw=log)






if __name__=='__main__':(D/'report/osd.json').write_text(json.dumps(run(rig,tools,rows,physical),indent=2))

