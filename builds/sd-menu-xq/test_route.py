"""Execute XN player path dispatch and playback setup on ARM with in-memory file callbacks."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xn'))
from prepare import *
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_R5,UC_ARM_REG_R4

import sys
sys.path.insert(0,str(ROOT.parent/'sd-menu-xm'))
from test_menu_play import Test,screen,tkhd
from test_xb import Context,RAM,UC_HOOK_CODE,UC_ARM_REG_R0,UC_ARM_REG_LR,UC_ARM_REG_PC
fw=(D/'out/EG1630XQ.BIN').read_bytes()
xm=(ROOT.parent/'sd-menu-xm/out/EG1630XM.BIN').read_bytes()
assert hashlib.sha256(fw).hexdigest()==json.loads((D/'report/build.json').read_text())['sha']
assert __debug__
def header(path):
 with path.open('rb') as src:return src.read(1024)
def run(image,src,bad=None,clip='A:\\DCIM\\100NZ_50\\DSC_0068.MOV'):
 orig=header(src)
 alt='A:\\Z50PLAY\\'+fnv(orig)
 files={clip:orig}
 saved=ROOT/'out/Z50PLAY'/fnv(orig)
 if saved.exists() and bad!='missing':files[alt]=header(saved)
 if bad=='wrong':files[alt]=header(SMALL)
 if bad=='short':files[alt]=files[alt][:200]
 if bad=='duration':
  block=bytearray(files[alt]);block[56]^=13;files[alt]=bytes(block)
 if bad=='offline':files={}
 c=Context(image)
 c.map(0xc1f57000,0x2000)
 c.map(0xc1816000,0x1000)
 c.map(0xc1f76000,0x1000)
 sd=0xc3001000
 c.map(sd,0x2000);c.map(0xd0395000,4096)
 c.word(0xd0395ef0,0x314d4453);c.word(0xd0395ef4,sd);c.word(sd,0x314d4453)
 actual=[]
 opened=[];called=[];alloc=[];active=[];paths={}
 def name(a):return bytes(c.u.mem_read(a,32)).split(b'\0',1)[0].decode('ascii')
 def hook(u,pc,n,_):
  a,b,z,e=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
  r=0
  if pc==0x102eb93e:
   assert b==0xc1816744
   actual.append(name(a))
   r=0 if bad=='fail' or (bad=='retry' and actual[-1]==alt) else 1
  elif pc==0x10172348:
   assert not alloc and a==2112
   if bad!='heap':r=RAM+0x1404;alloc.append(r)
  elif pc==0x1017235a:assert a==alloc.pop()
  elif pc==0x102e3642:paths[a]=name(b)
  elif pc==0x102e3646:
   key=paths[a];opened.append(key)
   assert b==z==0
   if key in files:r=0x04390080;active.append(a)
  elif pc==0x101db080:assert a%64==0 and b==1024
  elif pc==0x102e37b8:
   assert a==active[-1] and z==1024 and alloc[0]<=b and b+z<=alloc[0]+2112
   block=files[paths[a]]
   c.write(b,block);c.word(e,len(block));r=0x04390080
  elif pc==0x102e36d2:assert a==active.pop()
  elif pc in (0x10172f44,0x10172f3e):r=1
  elif pc==0x10172e60:called.append((a,b))
  else:raise AssertionError(hex(pc))
  u.reg_write(UC_ARM_REG_R0,r)
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 for pc in (0x102eb93e,0x10172348,0x1017235a,0x102e3642,0x102e3646,0x101db080,0x102e37b8,0x102e36d2,0x10172f44,0x10172f3e,0x10172e60):
  c.u.hook_add(UC_HOOK_CODE,hook,begin=pc,end=pc)
 c.write(0xc1f76a58,clip.encode().ljust(32,b'\0'))
 c.write(RAM+96,struct.pack('<7I',8,524288,0x0a440000,0x0a441000,1024,0x0a442000,1024))
 rc=c.call(0x104f0b2c,(0xc1f76a58,0x0a400000,RAM+96,RAM+108,1))
 queued=name(0xc1f580c4)
 assert queued==clip and rc==0 and len(called)==1
 u=c.u
 u.reg_write(UC_ARM_REG_R0,RAM+0x100)
 end=0x102c07f8 if bad=='fail' else 0x102c07b4
 u.emu_start(0x102c077d,end,count=200000)
 assert u.reg_read(UC_ARM_REG_PC)==end
 assert not alloc and not active
 assert name(0xc1f76a58)==clip and name(0xc1f580c4)==clip
 expected=([alt,clip] if bad in ('retry','fail') else [clip] if src==SMALL or bad else [alt])
 assert actual==expected,(actual,expected)
 u.reg_write(UC_ARM_REG_R5,15)
 u.reg_write(UC_ARM_REG_R4,73)
 sp=u.reg_read(UC_ARM_REG_SP)
 u.emu_start(0x11e1f4e9,0x11e1f4f2,count=400)
 assert u.reg_read(UC_ARM_REG_PC)==0x11e1f4f2 and u.reg_read(UC_ARM_REG_R4)==73
 result=struct.unpack('<4I',u.mem_read(sp+0x28,16))
 assert result==(1,{'missing':4,'offline':2,'heap':1,'short':4,'duration':5,'wrong':5,'retry':7,'fail':7}.get(bad,3 if src==SMALL else 6),int(bad!='fail'),0),result
 print(clip,actual,result)
 return dict(name=clip,case=bad or 'normal',attempts=actual,status=result)
if __name__=='__main__':
 cases=[run(fw,z) for z in (OG,WIDE,SMALL)]+[run(fw,OG,v) for v in ('missing','duration','short','wrong','heap','offline','retry','fail')]
 cases.extend(run(fw,OG,clip=p) for p in ['a:/dcim/100NZ_50/DSC_0068.MOV','\\DCIM\\100NZ_50\\DSC_0068.MOV','DCIM/100NZ_50/DSC_0068.MOV'])
 (D/'report/route.json').write_text(json.dumps(dict(sha=hashlib.sha256(fw).hexdigest(),physical=False,scope='CPU emulation to mux open with simulated file service, SD, clock and transport; no real H264',cases=cases),indent=2))
