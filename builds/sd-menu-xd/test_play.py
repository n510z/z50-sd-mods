# SPDX-License-Identifier: GPL-3.0-or-later
from build_xd import *
sys.path.insert(0,str(SOURCE.parents[1]))
import test_xb as xb
from test_xb import Test,SP,RAM,MOV,DPB,POOL,SLOTS,UC_ARM_REG_R4
def tkhd(t,header):
 c=t.c
 event=RAM+0x2000
 c.write(RAM+0x1000,bytes.fromhex(header))
 c.write(event,bytes(0x5c))
 assert c.call(0x102cf8c4,(RAM,RAM+0x1000))==0
 for i,fn in enumerate((0x102cf4a4,0x102cf3d4)):
    assert not c.call(fn,(RAM,SP+0x98+4*i))
 c.u.reg_write(UC_ARM_REG_R4,event)
 t.run(0x102c0932,0x102c093a)
 t.run(0x104f1844,0x104f18a4,0x43060010,event)
 return [c.read_word(MOV+i) for i in (4,8)]
def screen(t,w,h,dest=(720,480),slot=0,other=False):
 c=t.c
 c.map(0xc1f59000,4096)
 c.map(0xc1f67000,4096)
 y=c.read_word(SLOTS+4*slot) if slot>=0 else DPB+0x100
 c.write(SP+32,struct.pack('<14I',y,0,w,h,0xe0000000,0xe0000000+dest[0]*dest[1],*dest,*((0xe8000000,0xe8100000,640,360) if other else (0,0,0,0)),0,0))
 t.run(0x104f441e,0x104f4432)
 if not hasattr(t,'cache_hook'):
    from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
    def skip_cache(u,pc,size,data):
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    t.cache_hook=c.u.hook_add(xb.UC_HOOK_CODE,skip_cache,begin=0x101db010,end=0x101db010)
 t.run(0x1046437a,0x104644a4,SP+32)
 p=0xc1f592d8
 assert c.read_word(p+16)==y
 uv=c.read_word(p+20)-y
 pitch=c.read_word(p)
 assert pitch==c.read_word(p+4)
 width,rows=struct.unpack('<HH',c.u.mem_read(p+0x32,4))
 cmd=0xc1f59a08
 sx,sy=[c.read_word(cmd+i)&0xffffff for i in (8,20)]
 assert c.u.mem_read(cmd+8,20)==c.u.mem_read(cmd+40,20)
 assert (sx,sy)==((width<<16)//dest[0],(rows<<16)//dest[1])
 assert c.read_word(cmd+24)==dest[0]+(dest[1]<<16)
 assert (rows-1)*pitch+width<=uv and (rows//2-1)*pitch+width<=uv//2
 return [width,rows,pitch,uv,sx,sy]
def run():
 a,t=Test(SOURCE.read_bytes()),Test(FW.read_bytes())
 c=t.c
 logs={}
 for name,info in json.loads((HERE/'report/movies.json').read_text()).items():
    dims=tkhd(t,info['header'])
    assert dims==info['tkhd']==info['avc1']==info['size']
    w,h=dims
    data=t.test(w,h)
    sc=screen(t,w,h,data['lcd'][:2])
    assert sc[3]==data['codec_uv']
    if h==2560:
        assert sc[:4]==[3840,2560,3840,0x960000] and data["lcd"]==(576,384,72,48,648,432)
        for slot in range(10):
            for stale in (3216,3840):
                assert screen(t,stale,2160,data["lcd"][:2],slot=slot)==sc
        assert screen(t,3216,2160,slot=-1)[:4]==[3216,2160,3216,0x7e9000]
        for dual,panel in [(False,(1616,1080)),(True,(720,480))]:
            assert screen(t,w,h,panel,other=dual)[:4]==[3840,2560,3840,0x960000]
    else:
        assert sc[:3]==[w,h,w]
    print(name,dims,sc,flush=True)
    logs[name]=dict(decoder=data,scaler=sc)
 for wh in [(3840,2560),(3840,2160),(3216,2160),(1920,1080),(1280,720)]:
    for restart in (False,True):
        aa=a.test(*wh,restart)
        bb=t.test(*wh,restart)
        if wh==(3840,2560):
            assert aa['lcd']==(720,480,0,0,720,480)
            assert bb['lcd']==(576,384,72,48,648,432)
            aa['lcd']=bb['lcd']
        assert aa==bb and bb['codec_uv']==bb['screen_uv']
        for panel in (bb['lcd'][:2],bb['hdmi'][:2]):
            m,n=screen(a,*wh,panel),screen(t,*wh,panel)
            assert n==m
 for off in (0xa4,0x54,0):
    p=POOL+2*0xac+off
    saved=c.read_word(p)
    c.word(p,saved-1)
    t.test(3840,2560,broken=True)
    c.word(p,saved)
 c.map(0xc18fae0c,4)
 for state in (0,5,3):
    c.word(0xc18fae0c,state)
    c.u.reg_write(UC_ARM_REG_R4,RAM)
    c.write(RAM,struct.pack('<4H',0,38,720,442))
    t.run(0x11e15f5a,0x11e15f6e)
    assert struct.unpack('<4H',c.u.mem_read(RAM,8))==((0,0,720,480) if state==5 else (0,38,720,442))
 (HERE/'report/play.json').write_text(json.dumps(dict(sha256=sha(FW.read_bytes()),passed=True,headers=logs,bad_pool=3,compare_restart=10,physical_display_tested=False),indent=2))
if __name__=='__main__':run()
