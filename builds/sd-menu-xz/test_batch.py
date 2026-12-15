from probe import *
from test_library import SETUP
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
import build_nka as nka
FOLDER=r'A:\DCIM\100NZ_50\X'.replace('X','')
LOG=r'A:\MODS\LOGS\LUTTEST.TXT'
# Allow more than the platform fixture's 8 directory entries for this test.
import inspect,textwrap,test_apps_s142 as fixture142
scope=dict(vars(fixture142))
exec("class Expanded(fixture142.Camera):\n"+textwrap.indent(textwrap.dedent(inspect.getsource(fixture142.Camera.service)).replace("names[:8]", "names[:24]").replace("0x220*8","0x220*24"),"    "),dict(scope,fixture142=fixture142),scope)
from test_menu import Lab
class CameraBatch(Lab):
 def service(self,u,addr,size,name):
  if name=='list':return scope["Expanded"].service(self,u,addr,size,name)
  return super().service(u,addr,size,name)
import test_live
test_live.Lab=CameraBatch
def run(case,menu=False):
 m,mount=make(1,config=False)
 m.files={'A:'+chr(92)+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file() and p.suffix!='.CFG'}
 m.files[FOLDER+'DSC_0122.JPG']=b'old'
 up=photo(m)
 up(movie=0)
 u=m.u
 s=m.word(state+4)
 assert not m.call(0x11e1b289,s,m.p+256+20*12,0,0)
 assert data(m)['name']=='ARCTIC.Z3D'
 m.word(0xd0395ee4,0)
 if case=='video':select_mode(m,1)
 if case=='old':m.word(0x11e1fb9c,0)
 if not any(lo<=0x101acc7a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(0x101ac000,4096)
 keys=[];pulses=[];captures=[]
 def hook(u,addr,size,_):
  assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0, 'UI is still suspended'
  key=m.word(m.word(u.reg_read(UC_ARM_REG_R0)+4))&0xc0000000
  keys.append(key)
  if key==0xc0000000:
   assert keys[-2]==0x80000000
   d=data(m);pulses.append(d['name'] if d['effect'] in (24,32) else d['effect'])
   captures.append(sha(bytes(u.mem_read(0x20380000,0x6000))))
   if case!='timeout':
    m.files[FOLDER+'DSC_%04d.JPG'%(122+len(pulses))]=b'jpeg'
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 u.hook_add(UC_HOOK_CODE,hook,None,begin=0x101acc7a,end=0x101acc7a)
 def wait(m,n):
  if menu and not keys and m.events and m.waits[-1] not in [24,25]:m.script(m,n)
  if case=='cancel' and len(pulses)==2:m.keys('menu')
 m.on_wait=wait
 if menu:
  assert m.call(mount(SETUP)['APPS'])==0
  print('APPS',hex(m.word(REQ)),flush=True)
  m.word(0xd0395ee0,0x314e5552)
  rc=m.menu('down','@app','ok')
  print(m.shots,flush=True)
 else:
  app=m.files[r'A:\MODS\APPS\LUTTEST.NKA']
  _,size,_,image,bss,entry,reloc_off,relocs=struct.unpack_from(nka.HEADER,app)[:8]
  base=m.malloc(image+bss,limited=False)
  body=bytearray(app[size:size+image])
  for site in struct.unpack_from(f'<{relocs}I',body,reloc_off):
   struct.pack_into('<I',body,site,struct.unpack_from('<I',body,site)[0]+base)
  u.mem_write(base,bytes(body)+bytes(bss))
  m.word(0xd0395ee0,0x314e5552)
  rc=m.call(base+entry,0x11e17aac,0,0)
 log=m.written.get(LOG,b'').decode()
 print(case,hex(rc),pulses,data(m),list(m.written),log,flush=True)
 assert not m.position and (not keys or keys[-1]==0)
 assert data(m)['name']=='ARCTIC.Z3D' and not data(m)['generation']
 assert not set(m.written)-{LOG}
 if case in ('old','video'):assert not keys
 elif case=='timeout':assert len(pulses)==1 and 'NO NEW JPEG' in log
 elif case=='cancel':assert len(pulses)==2 and 'CANCEL' in log
 else:
  assert len(pulses)==18 and 'DONE 18' in log and 'RESTORED ARCTIC.Z3D' in log
  assert pulses[:3]==[0,'SUNSET.Z3D','ARCTIC.Z3D'] and len(set(pulses))==18
  assert len(set(captures[i] for i in [0,1,2,*range(7,18)]))==14
 return dict(case=case,pulses=pulses,returned=rc,log=log,registers=captures)
if __name__=='__main__':
 cases=['ok','timeout','cancel','video','old'] if '--all' in sys.argv else ['ok']
 tests=[run(c,'--menu' in sys.argv and c=='ok') for c in cases]
 Path('report/sd-batch.json' if card_readback else 'report/batch.json').write_text(json.dumps(dict(fw=sha(raw),app=sha((sd/'MODS/APPS/LUTTEST.NKA').read_bytes()),cases=tests,mock='RTOS, settings, keys, files, shutter and JPEG'),indent=2))

