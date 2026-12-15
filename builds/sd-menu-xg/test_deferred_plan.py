"""Offline only. Test planning the complete WV allocation while 1B teardown is pending.
ARM services for resource release and the queue are simulated as in reproduce_deferred.py.
No output BIN, camera or SD access."""
from pathlib import Path
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
p=Path(__file__).resolve().parent
fixture=(p/'reproduce_deferred.py').read_text().split('tests=[]')[0]
exec(compile(fixture,str(p/'reproduce_deferred.py'),'exec'))
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def patch_test(a,s):
 b=bytes(ks.asm(s,a)[0])
 assert len(b)<=0x1942c-0x19218
 u.mem_write(a,b)
 u.ctl_remove_cache(a,a+len(b))
# Redirect only the pending case to the offline simulation. Keep 1B alive
# at its own FHD address. No alteration to Nikon release/retry services or flags.
patch_test(0x11e18f14,'b.w 0x11e19218')
patch_test(0x11e19218,"""
 ldr r1,=0xc18db680
 ldr r3,[r1]
 cbnz r3,later
 b.w 0x11e18f1a
 later:
 cmp r3,#1
 bne deny
 ldr r1,=0xc261edbc
 ldr r3,[r1,#108]
 ldr r0,=0xefc2c000
 cmp r3,r0
 bne deny
 ldr.w r0,[r1,#180]
 ldr.w r3,[r1,#184]
 orrs r0,r3
 bne deny
 ldr r1,=0xc18db870
 ldr.w r3,[r1,#432]
 cmp r3,#1
 bne deny
 movs r3,#81
 loop:
 cmp r3,#54
 beq skip
 ldr r0,[r1]
 cmp r0,#0
 bne deny
 skip:
 adds r1,#16
 subs r3,#1
 bne loop
 b.w 0x11e18f2c
 deny:
 b.w 0x11e18f52
""")
old=records(fw,TAB[2])[27]
low,hi=old[4],old[4]+old[1]
overlaps=[]
for k,v in records(fw,TW).items():
 if v[1] and v[4]:
  if not (hi<=v[4] or v[4]+v[1]<=low): overlaps.append(k)
print('Old 1B overlaps',overlaps)
assert overlaps==[28,29]
# The native address test by itself lets both spans through. For the model
# only, defer 1C/1D through the same retry path until FHD 1B is actually gone.
def protect(u,pc,n,_):
 if c.read_word(BASES+27*4)!=low or c.read_word(0xc18db870+16*27)!=1:return
 ptr=reg(r0)
 if ptr in [c.read_word(T+4*k) for k in overlaps]:
  setr(r0,0)
  setr(UC_ARM_REG_PC,reg(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,protect,begin=0x1012180c,end=0x1012180c)
cases=[]
for group in [(),(27,),(45,),(46,),(27,45),(27,46),(27,)]:
 switch(2,TAB[2])
 for a,v in [(REQ,MAGIC),(ACT,MAGIC),(OG25,0),(WIDE,0),(GUARD,0x55555555)]:c.word(a,v)
 c.write(0xc24e96fc,struct.pack('<III',2,4,0))
 busy.update(group)
 c.write(RAM,struct.pack('<III',3,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 mid=view()
 for k in group:assert mid[1+[27,45,46].index(k)]==records(fw,TAB[2])[k][4]
 if 27 in group:
  print('deferred',[(k,hex(c.read_word(BASES+k*4)),c.read_word(0xc18db874+16*k)) for k in overlaps])
  for k in overlaps:
   assert not c.read_word(BASES+4*k) and c.read_word(0xc18db874+16*k)==1
 if group:
  assert c.read_word(FLAG)==1
  busy.clear()
  assert c.call(0x101222e2,(group[0],))==1
 stable=view()
 assert not c.read_word(FLAG)
 usewv=group in [(),(27,)]
 assert regions==records(fw,TW if usewv else T)
 slots=getring(60)
 assert slots==(60 if usewv else 48)
 cases.append(dict(held=group,intermediate=mid,stable=stable,slots=slots))
 print(group,list(map(hex,mid)),list(map(hex,stable)),slots)
(doc/'plan-only.json').write_text(json.dumps(dict(physical=False,bin_created=False,overlap_pools_held=overlaps,scope='simulated late release + explicit model-only hold of pools 1C/1D. No capture or flash.',cases=cases),indent=2))
