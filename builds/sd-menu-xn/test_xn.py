"""Execute XN player path dispatch and playback setup on ARM with in-memory file callbacks."""
from prepare import *
import sys
sys.path.insert(0,str(ROOT.parent/'sd-menu-xm'))
from test_menu_play import Test,screen,tkhd
from test_xb import Context,RAM,UC_HOOK_CODE,UC_ARM_REG_R0,UC_ARM_REG_LR,UC_ARM_REG_PC
fw=(ROOT/'out/EG1630XN.BIN').read_bytes()
xm=(ROOT.parent/'sd-menu-xm/out/EG1630XM.BIN').read_bytes()
assert hashlib.sha256(fw).hexdigest()==json.loads((ROOT/'report/build.json').read_text())['sha256']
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
 opened=[];called=[];alloc=[];active=[];paths={}
 def name(a):return bytes(c.u.mem_read(a,32)).split(b'\0',1)[0].decode('ascii')
 def hook(u,pc,n,_):
  a,b,z,e=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
  r=0
  if pc==0x10172348:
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
 for pc in (0x10172348,0x1017235a,0x102e3642,0x102e3646,0x101db080,0x102e37b8,0x102e36d2,0x10172f44,0x10172f3e,0x10172e60):
  c.u.hook_add(UC_HOOK_CODE,hook,begin=pc,end=pc)
 c.write(0xc1f76a58,clip.encode().ljust(32,b'\0'))
 c.write(RAM+96,struct.pack('<7I',8,524288,0x0a440000,0x0a441000,1024,0x0a442000,1024))
 rc=c.call(0x104f0b2c,(0xc1f76a58,0x0a400000,RAM+96,RAM+108,1))
 queued=name(0xc1f580c4)
 expected=alt if image is fw and src in (OG,WIDE) and bad is None and clip.startswith('A:\\DCIM') else clip
 assert rc==0 and queued==expected and not active and not alloc,(rc,queued,expected,opened)
 assert name(0xc1f76a58)==clip and len(called)==1
 params=struct.unpack('<9I',c.u.mem_read(0xc1f580e4,36))
 assert params==(0x0a400000,8,524288,0x0a440000,0x0a441000,1024,0x0a442000,1024,1),params
 return dict(file=src.name,case=bad or 'normal',queued=queued,reads=opened)
if __name__=='__main__':
 cases=[run(fw,z) for z in (OG,WIDE,SMALL)]+[run(fw,OG,v) for v in ('missing','duration','short','wrong','heap','offline')]
 cases.append(run(fw,OG,clip='A:\\OTHER\\DSC_0068.MOV'))
 cases.append(run(xm,OG))
 print('routes',[(x['case'],x['queued']) for x in cases])
 tests=[]
 for image in [fw,xm]:
  t=Test(image)
  player=[]
  for src in (OG,WIDE,SMALL):
   file=ROOT/'out/Z50PLAY'/fnv(header(src))
   if image is xm or not file.exists():file=src
   data=header(file);at=data.index(b'tkhd')-4
   size=tkhd(t,data[at:at+92].hex())
   assert tuple(size)==(u(data,232)>>16,u(data,236)>>16)
   for restart in (False,True):
    v=t.test(*size,restart)
    should=size[0]*size[1] if size[0]!=3216 else 3840*2160
    assert v['codec_uv']==v['screen_uv']==should
    for j in range(v['slots']):
     if size[0]==3216 and j>0:break
     assert screen(t,*size,(720,480),j)[3]==should
    player.append(v)
  for size in [(3840,2160),(1920,1080),(1280,720)]:
   player.append(t.test(*size))
  tests.append(player)
 assert tests[0]==tests[1]
 result=dict(sha256=hashlib.sha256(fw).hexdigest(),physical=False,scope='Thumb and ARM code, real request queue copy. Mock heap, mutex, file I/O and events. Decoder registers emulated, no hardware frames.',routes=cases,playback=tests[0])
 (ROOT/'report/arm.json').write_text(json.dumps(result,indent=2))
 print('PASS')
