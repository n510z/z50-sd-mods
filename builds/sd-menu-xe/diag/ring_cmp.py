import sys,struct
sys.path.insert(0,r'Z:\proshivka\emulator\emulator')
sys.path.insert(0,r'Z:\proshivka\emulator\tools')
from z50_native import Context,RAM
from unicorn.arm_const import *
from unicorn import UC_HOOK_CODE
BASE=0x10020000
imgs={
 'stock':r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin',
 'WW':r'Z:\proshivka\open+lut\sd-menu-ww\out\EG1630WW.BIN',
 'XB':r'Z:\proshivka\open+lut\sd-menu-xb\out\EG1630XB.BIN',
 'XD':r'Z:\proshivka\open+lut\sd-menu-xd\out\EG1630XD.BIN',
}
def setup(c,og):
    for a in (0xd0395000,0xd038e000,0xd038c000,0xc24df000,0xc24e9000,0xc18c0000,0xc1816000):
        try:c.map(a,4096)
        except Exception:pass
    c.word(0xc24df5f4,1)
    if og:
        c.word(0xd0395ec0,0x3154474f); c.word(0xd0395ec4,0x3154474f)
        if og==25:c.word(0xd038eae0,0x3532474f)
        c.write(0xc24e96fc,struct.pack('<III',2,4 if og==30 else 5,0))
def ring(raw,og,request,state=2):
    ctx=Context(raw); setup(ctx,og)
    for base in (0xC261EF24,0xC18DB65C,0xC261EDBC):
        ctx.map(base,0x200)
    ctx.word(0xC261EF24+0x44,0); ctx.word(0xC18DB65C+12,0)
    _,capacity,_,_,addr,_=struct.unpack_from('<6I',raw,0x1136A94C-BASE)
    ctx.word(0xC261EDBC+4*0x2D,addr)
    ctx.word(RAM,state)
    res=[]
    def ic(u,a,size,user):
        if a==0x100E4FB8: res.extend(struct.unpack('<4I',u.mem_read(u.reg_read(UC_ARM_REG_R0),16)))
        u.reg_write(UC_ARM_REG_R0,1); u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for a in (0x101222E2,0x100E4F1E,0x10172F44,0x100E4FB8,0x10172F3E):
        ctx.u.hook_add(UC_HOOK_CODE,ic,begin=a,end=a)
    ctx.call(0x101272AA,(RAM,request))
    return res,hex(capacity)
for n,p in imgs.items():
    raw=open(p,'rb').read()
    (op,)=struct.unpack_from('<H',raw,0x100AE42E-BASE)
    print(n,'slot-count insn',hex(op))
    for og in (0,30,25):
        for st in (1,2):
            try: r=ring(raw,og,op&255,st)
            except Exception as e: r=('ERR',str(e)[:80])
            print('  og',og,'state',st,r)
