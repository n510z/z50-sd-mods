from pathlib import Path
import sys
def load_file(n):return Path(n+'.py').read_text(encoding='utf-8-sig')
installed='--sd' in sys.argv
overlay="""
kit=Path('cal/card')
for f in kit.rglob('*'):
 if f.is_file():
  name='A:'+chr(92)+str(f.relative_to(kit))
  if not installed:m.files[name]=f.read_bytes()
  assert m.files[name]==f.read_bytes(),name
"""
if sys.argv[1]=='video':
 sys.argv[1]='oddprep'
 v=load_file('video_lab')
 v=v[:v.index("if '--sd' not in sys.argv:")]+overlay+"app=r'A:\\MODS\\APPS\\CALVID.NKA'\n"+v[v.index("if '--v1' in sys.argv:"):]
 exec(v)
 for i in range(1,18):
  p=tmp+0x5000+i*80
  fn='CV%02d.Z3D'%i
  u.mem_write(p,struct.pack('<5I',p+32,p+48,6,0,2))
  u.mem_write(p+32,b'CAL\0')
  u.mem_write(p+48,fn.encode()+b'\0')
  rows[fn]=p
 v=load_file('test_video').replace('VIDEO LUT','CAL VIDEO')
 v=v[v.index('assert len(order)'):]
 order=['OFF']+['CV%02d.Z3D'%i for i in range(1,18)]
 v=v.replace("m.menu('down','down',*","m.menu('down','down','down','down','down',*").replace("b'\\x01'","b'\\x03'").replace("out=Path('report/video/v2')","out=Path('cal')").replace("task+('-v1'","'video'+('-v1'")
 exec(v)
 assert log.count('CHK ')==72 and log.count('AGAIN OK')==34 and 'AGAIN MISS' not in log
 print('trace',len(log),log[-240:])
else:
 src=load_file('test_batch').split('def run(')[0].replace('names[:24]','names[:80]').replace('0x220*24','0x220*80')
 exec(src)
 m,mount=make(1,config=False)
 sd=Path('E:/')
 m.files={'A:'+chr(92)+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file()}
 for p in (sd/'DCIM/100NZ_50').glob('*'):
  if p.is_file():m.files[FOLDER+p.name]=b'old'
 exec(overlay)
 exec(load_file('test_lut').split('from xx_lab import *')[1].split('up,stock,h=fixture(m)')[0])
 up=photo(m)
 up(movie=0)
 u=m.u;s=m.word(state+4)
 before=data(m)
 m.word(0xd0395ee4,0)
 if not any(lo<=0x101acc7a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(0x101ac000,4096)
 keys=[];osd=[];shots=[]
 def hook(u,addr,size,_):
  keys.append(m.word(m.word(u.reg_read(UC_ARM_REG_R0)+4))&0xc0000000)
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 u.hook_add(UC_HOOK_CODE,hook,None,begin=0x101acc7a,end=0x101acc7a)
 def wait(m,n):
  step=m.waits[-1]
  if step==50 and 'CAL PHOTO' in m.text(5):
   msg=m.text(6)[1:29].strip()
   if msg not in osd:osd.append(msg)
   return
  if not keys and m.events and step not in [24,25]:m.script(m,n)
  if keys and step==25 and len([k for k in osd if 'PRESS SHUTTER' in k])>len(shots):
   assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0
   i=len(shots);name=data(m)['name']
   assert name==('CP%02d.Z3D'%i if i else 'OFF'),name
   shots.append(name)
   m.files[FOLDER+'DSC_%04d.JPG'%(151+i)]=b'fixture'
 m.on_wait=wait
 assert not m.call(mount(SETUP)['APPS'])
 m.word(0xd0395ee0,0x314e5552)
 m.menu('down','down','down','down','@cal-apps','ok')
 log=next((b.decode() for p,b in m.written.items() if '\\LUT0' in p),'')
 print(keys,osd,shots,len(log),log[-180:],data(m))
 assert keys==[0x80000000,0] and len(shots)==18 and 'DONE 18' in log and len(m.written)==1
 assert before['name']==data(m)['name'] and before['generation']==data(m)['generation']
 Path('cal/photo'+('-sd' if installed else '')+'.json').write_text(json.dumps(dict(app=sha(m.files[r'A:\MODS\APPS\CALPIC.NKA']),fw=sha(raw),shots=shots,log=log,physical=False),indent=1))

