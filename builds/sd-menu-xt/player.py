from pathlib import Path
import sys,struct,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from test_menu_play import Test as Base,DPB,MOV,SLOTS,POOL,tkhd
from test_xb import SP,REGS,STOP,UC_ARM_REG_SP,UC_HOOK_CODE,UC_ARM_REG_PC,UC_ARM_REG_LR
fw=(D/'out/EG1630XT.BIN').read_bytes()
base=(D.parent/'sd-menu-xs/out/EG1630XS.BIN').read_bytes()
class Test(Base):
 def run(self,start,stop,*args):
  # Retain a hard instruction limit. Avoid a Windows watchdog thread per short ARM fragment.
  u=self.c.u
  for k,v in zip(REGS,args):u.reg_write(k,v)
  u.reg_write(UC_ARM_REG_SP,SP)
  u.reg_write(UC_ARM_REG_LR,STOP|1)
  u.emu_start(start|1,stop,count=200000)
  assert u.reg_read(UC_ARM_REG_PC)==stop
  return u.reg_read(REGS[0])
def scale(t,w,h,dest,slot=0,mode='first'):
 c=t.c
 for a in (0xc1f59000,0xc1f67000):c.map(a,4096)
 y=c.read_word(SLOTS+slot*4) if slot>=0 else DPB+0x100
 a=(0xe0000000,0xe0000000+dest[0]*dest[1],*dest)
 b=(0xe8000000,0xe8100000,480,320)
 nil=(0,)*4
 first,second={'first':(a,nil),'second':(nil,a),'dual':(a,b)}[mode]
 c.write(SP+32,struct.pack('<14I',y,0,w,h,*first,*second,0,0))
 t.run(0x104f441e,0x104f4432)
 if not hasattr(t,'cache_hook'):
  def skip(u,pc,size,data):u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
  t.cache_hook=c.u.hook_add(UC_HOOK_CODE,skip,begin=0x101db010,end=0x101db010)
 t.run(0x1046437a,0x104644d4,SP+32)
 p=0xc1f592d8
 x=c.read_word(p+16)-y
 uv=c.read_word(p+20)-y-x
 pitch=c.read_word(p)
 assert pitch==c.read_word(p+4)
 width,rows=struct.unpack('<HH',c.u.mem_read(p+0x32,4))
 cmd=0xc1f59a08
 sx,sy=[c.read_word(cmd+i)&0xffffff for i in (8,20)]
 assert c.u.mem_read(cmd+8,20)==c.u.mem_read(cmd+40,20)
 assert (sx,sy)==((width<<16)//dest[0],(rows<<16)//dest[1]),(sx,sy,width,rows,dest)
 assert c.read_word(cmd+24)==dest[0]+(dest[1]<<16)
 assert x+width<=pitch and (rows-1)*pitch+x+width<=uv and (rows//2-1)*pitch+x+width<=uv//2
 return [width,rows,pitch,uv,x,sx,sy]
def run():
 t,ref=Test(fw),Test(base)
 c=t.c
 report=[]
 for wh in [(3840,2560),(3840,2160),(4096,2304),(3216,2160),(1920,1080),(1280,720),(3840,2560)]:
  for restart in (False,True):
   w,h=wh
   v=t.test(w,h,restart)
   assert v==ref.test(w,h,restart) and t.bus==ref.bus
   for path in ('second','first','dual'):
    for panel in [(720,480),v['lcd'][:2],v['hdmi'][:2]]:
     for slot in range(v['slots']):
      res=scale(t,w,h,panel,slot,path)
      if h==2560:
       assert res[:5]==[3168,2112,3840,0x960000,320],res
       for stale in (3216,3840):
        assert scale(t,stale,2160,panel,slot,path)==res
      else:
       assert res==scale(ref,w,h,panel,slot,path)
      report.append((wh,restart,path,panel,slot,res))
   if h==2560:
    assert scale(t,w,h,(720,480),-1)[:5]==[w,h,w,w*h,0]
    for i in [1,10]:
     a=SLOTS+4*i
     old=c.read_word(a)
     c.word(a,old+32)
     assert scale(t,w,h,(720,480))[:5]==[w,h,w,w*h,0]
     c.word(a,old)
   print(wh,restart,res)
 for off in (0xa4,0x54,0):
  a=POOL+2*0xac+off
  old=c.read_word(a)
  c.word(a,old-1)
  for wh in [(4096,2304),(3840,2560)]:t.test(*wh,broken=True)
  c.word(a,old)
 for info in json.loads((D.parent/'sd-menu-xd/report/movies.json').read_text()).values():
  assert tkhd(t,info['header'])==info['size']==info['avc1']
  t.test(*info['size'])
 t.test(3840,2560)
 header=json.loads(next((D.parent/'sd-menu-xm-play4/report').glob('check-*/header.json')).read_text())['header']
 for i in range(10):c.word(SLOTS+4*i,header[4]+0xe10000*i)
 out=scale(t,3840,2560,header[14:16],0,'second')
 print('XM packet',out,len(report))
 assert out[:5]==[3168,2112,3840,0x960000,320]
 return dict(physical=False,recorded_XM_header=header[:16],replay=out,tests=len(report),runs=report)
if __name__=='__main__':(D/'report/player.json').write_text(json.dumps(run()))


