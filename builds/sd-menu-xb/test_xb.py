# SPDX-License-Identifier: GPL-3.0-or-later
"""Native XB and XA comparison. No SD writes or camera connection."""
from build_xb import *
import sys
sys.path.insert(0,str(ROOT/'emulator/tools'))
from z50_native import Context,RAM,STACK,STOP
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
POOL=0xc1f69af4
MOV=0xc1f6a898
SLOTS=0xc1f7684c
DPB=0xd0000000
SP=STACK+0xf0000
REGS=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
class Test:
 def __init__(self,image):
    self.c=c=Context(image)
    for addr,n in [(POOL,0x11000),(0xc1d77000,4096),(0xc180a000,4096),(0xc1816000,4096)]:c.map(addr,n)
    self.bus=[]
    self.alloc=RAM+0x3000
    # Memory allocator, RTOS / hardware services and register sink only.
    def cb(u,pc,size,userdata):
        x,y,z,t=[u.reg_read(i) for i in REGS]
        v=0
        if pc==0x1036b60c:
            v=self.alloc
            self.alloc+=0x200
        elif pc==0x102bf612:self.bus.append((x,y))
        elif pc==0x1036b5d4:v=64
        elif pc in [0x104f0b28,0x104f0b4c,0x104f0b50]:v=1
        u.reg_write(REGS[0],v)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for pc in [0x1036b60c,0x1036b5d4,0x104ed464,0x104ed49a,0x102bf608,0x102beeea,0x102bf612,0x104d63fc,0x1050774e,0x104f0b28,0x104f0b4c,0x104f0b50,0x104ed5a2]:
        c.u.hook_add(UC_HOOK_CODE,cb,begin=pc,end=pc)
    c.call(0x104f0bf0)
    for i,base in enumerate([0xe0000000,0xe8000000,DPB,RAM+0x10000]):
        p=POOL+i*0xac
        count=c.u.mem_read(p,1)[0]
        assert count==[2,2,13,1][i]
        c.write(RAM,bytes(0xa4))
        c.call(0x104f0d8a,(i,0,RAM))
        assert c.u.mem_read(RAM,1)[0]==1
        for k in range(1):
            c.word(RAM+4+4*k,base)
            base+=c.read_word(RAM+0x54+4*k)
        c.call(0x104f0e12,(i,RAM))
        if i==2:assert base==DPB+13*0xbdd800
 def run(self,start,stop,*args):
    u=self.c.u
    for k,v in zip(REGS,args):u.reg_write(k,v)
    u.reg_write(UC_ARM_REG_SP,SP)
    u.reg_write(UC_ARM_REG_LR,STOP|1)
    u.emu_start(start|1,stop,timeout=3000000,count=200000)
    assert u.reg_read(UC_ARM_REG_PC)==stop,hex(u.reg_read(UC_ARM_REG_PC))
    return u.reg_read(REGS[0])
 def fit(self,w,h,panel):
    c=self.c
    c.write(RAM,struct.pack('<I2H4H2H4x',1,0,0,0,0,*panel,1,1))
    c.call(0x104b428c,(w,h,0,RAM,RAM+64))
    return struct.unpack('<2H4h',c.u.mem_read(RAM+68,12))
 def info(self,w,h):
    c=self.c
    c.write(RAM,struct.pack('<HHI',0,w,0))
    c.u.reg_write(UC_ARM_REG_R4,RAM)
    c.u.reg_write(UC_ARM_REG_R5,0)
    c.u.reg_write(UC_ARM_REG_R6,1)
    self.run(0x104b2d6c,0x104b2db2,h)
    assert struct.unpack('<HH',c.u.mem_read(RAM+2,4))==(w,h)
    return c.u.mem_read(RAM+6,1)[0]
 def test(self,w,h,restart=False,broken=False):
    c=self.c
    self.bus.clear()
    c.write(MOV+4,struct.pack('<II',w,h))
    c.write(MOV+16,struct.pack('<II',1001 if w==3216 else 1000,30000 if w==3216 else 25000))
    cls=c.call(0x104f232a,(w,h))
    c.call(0x104f1934)
    assert c.read_word(SLOTS)==DPB
    ok=self.run(*((0x104f2862,0x104f29a6) if restart else (0x104f236e,0x104f24a8)))
    if broken:
        assert not ok and not self.bus
        return
    assert ok==1,(w,h,cls)
    ctx=c.read_word(0xc180a7c0)
    assert ctx
    assert c.call(0x104ed6f2,(ctx,0))==0
    def reg(a):return [y for x,y in self.bus if x==a]
    count,=reg(0xf1c)
    uv,=reg(0x4d4)
    addr=reg(0x43c)
    assert reg(0x438)==list(range(count))
    assert addr==[DPB+uv*3//2*k for k in range(count)]
    assert addr[-1]+uv*3//2<=DPB+13*0xbdd800
    if cls==0:
        assert list(struct.unpack('<13I',c.u.mem_read(SLOTS,52)))==addr+[0]*(13-count)
    c.write(SP+32,struct.pack('<IIII',DPB,0,w,h))
    self.run(0x104f441e,0x104f4432)
    assert c.read_word(SP+40)==w
    return dict(size=[w,h],restart=restart,info=self.info(w,h),decoder=cls,slots=count,step=addr[1]-addr[0],codec_uv=uv,screen_uv=c.read_word(SP+36)-DPB,lcd=self.fit(w,h,(720,480)),hdmi=self.fit(w,h,(1920,1080)))
def main():
    a,b=Test(SOURCE.read_bytes()),Test(FW.read_bytes())
    results=[]
    for w,h in [(3840,2560),(3840,2160),(3216,2160),(1920,1080),(1280,720)]:
        for restart in (False,True):
            x=a.test(w,h,restart)
            y=b.test(w,h,restart)
            print(w,h,restart,y)
            assert y['codec_uv']==y['screen_uv']
            if h==2560:
                assert (x['info'],x['decoder'])==(5,1)
                assert (y['info'],y['decoder'],y['slots'],y['codec_uv'])==(0,0,10,0x960000)
                assert y['lcd']==(720,480,0,0,720,480)
                assert y['hdmi']==(1616,1080,152,0,1768,1080)
            else:assert x==y
            results.append(dict(xa=x,xb=y))
    cases=0
    for w in (640,1280,1920,3216,3248,3839,3840,3841,4096):
        for h in (424,480,576,720,1080,2160,2559,2560,2561):
            if (w,h)==(3840,2560):continue
            assert a.info(w,h)==b.info(w,h)
            assert a.c.call(0x104f232a,(w,h))==b.c.call(0x104f232a,(w,h))
            for panel in ((720,480),(1024,768),(1920,1080),(3840,2160)):
                assert a.fit(w,h,panel)==b.fit(w,h,panel)
            cases+=1
    for off in (0xa4,0x54,0):
        p=POOL+2*0xac+off
        saved=b.c.read_word(p)
        b.c.word(p,saved-1)
        b.test(3840,2560,broken=True)
        b.c.word(p,saved)
    report=dict(sha256=sha(FW.read_bytes()),passed=True,stock_comparisons=cases,bad_pool_tests=3,results=results)
    (HERE/'report/arm.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
