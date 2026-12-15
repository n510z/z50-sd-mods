from trace import *
m,mount=lab.prepare(False)
m.files['A:\\MOD01.Z50']+=b'mode|OG25:72/60|WIDE 4096x2304 25p\n'
def cmp(u,a,n,d):
 def st(r):
  try:return bytes(u.mem_read(u.reg_read(r),24)).split(b'\0')[0]
  except:return b'?'
 t1,t2=st(UC_ARM_REG_R0),st(UC_ARM_REG_R1)
 if any(b'OG' in s or b'WIDE' in s for s in (t1,t2)): print(hex(u.reg_read(UC_ARM_REG_LR)),t1,t2)
m.u.hook_add(UC_HOOK_CODE,cmp,begin=0x11e196be,end=0x11e196be)
print(mount(FRAME))
