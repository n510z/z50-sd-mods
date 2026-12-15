"""XZ ARM, real SD configuration in memory. No writes to camera files."""
from pathlib import Path
import sys
# Reuse stock groups, real movie bank layout and service fixtures.
sys.argv.insert(1,'odd')
exec(Path('video_lab.py').read_text().replace("assert m.files[menu]==Path('video/MOD03.Z50').read_bytes() and m.files[app]==Path('video/VIDLUT.NKA').read_bytes()",""))
m.files[menu]=Path('E:/MODS/MENU/MOD03.Z50').read_bytes()
kit=Path('cal2/card')
installed='--sd' in sys.argv
manifest={}
for f in kit.rglob('*'):
 if f.is_file():
  name='A:\\'+str(f.relative_to(kit))
  if not installed:m.files[name]=f.read_bytes()
  assert m.files[name]==f.read_bytes(),name
  manifest[name]=sha(m.files[name])
m.u.mem_map(0xed733000,0x100000)
def change(mode):
 select_mode(m,mode)
 up(movie=mode,reset=False)
def launch_cal(mode,index,keys):
 change(mode)
 m.word(0xd0395ee0,0);m.word(0xd0395ee4,0);m.keys()
 assert not m.call(mount(SETUP)['APPS'])
 m.word(0xd0395ee0,0x314e5552)
 sequence=['']+[item for key in keys for item in (key,'')]
 osd=[]
 def keyfeed(m,n):
  delay=m.waits[-1]
  if delay==35:
   if not sequence:raise AssertionError(m.text(1))
   k=sequence.pop(0)
   if k.startswith('@'):
    m.events=[k];m.script(m,n)
    print(m.shots[k][1:10],flush=True)
   else:m.keys(*([k] if k else []))
  elif delay==50:
   if m.text(6) not in osd:osd.append(m.text(6))
  elif m.events and delay not in [24,30]:m.script(m,n)
 m.on_wait=keyfeed
 m.menu('down','down','down','@calmenu','ok')

 m.on_wait=None
 print('menu',mode,index,data(m),osd,flush=True)
 if index is not None:
  assert any(('VIDEO / SELECTED' if mode else 'PHOTO / SELECTED') in x for x in osd),osd
  assert data(m)['name']==('ZC'+('%02d.Z3D'%index) if index else 'OFF')
 assert not m.written,m.written.keys()
 assert not m.position
launch_cal(1,15,['right','right','down','down','down','@cal-video','ok'])
launch_cal(0,2,['right','up','@cal-photo','ok'])
launch_cal(0,None,['menu'])
assert data(m)['name']=='ZC02.Z3D'
launch_cal(0,0,['up','up','ok'])
results={}
for mode in (0,1):
 change(mode)
 addr=tmp+0x7a00
 for i in range(18):
  code='ZC'+('%02d'%i) if i else 'OFF'
  name=code+'.Z3D' if i else 'OFF'
  u.mem_write(addr,struct.pack('<5I',addr+32,addr+64,6,0,2))
  u.mem_write(addr+32,b'CAL\0')
  u.mem_write(addr+64,name.encode()+b'\0')
  assert not m.call(0x11e1b289,s,addr,mode,0),name
  if i:
   assert data(m)['name']==name and data(m)['slot'] in (3,4)
   assert bytes(u.mem_read(d+(data(m)['slot']-3)*816,816))==m.files['A:\\MODS\\LUTS\\'+code+'.D4P']
  up(movie=mode,reset=False)
  assert m.word(d+0x66c)==(15 if i else 0),(name,m.word(d+0x66c))
  results[str(mode)+'/'+code]=sha(b''.join(capture()))
 assert len(set(x for k,x in results.items() if k.startswith(str(mode))))==18
assert not m.written
Path('cal2/'+('sd' if installed else 'staged')+'.json').write_text(json.dumps(dict(manifest=manifest,fw=sha(raw),registers=results,physical=False),indent=1))
print('PASS',len(results),len(manifest))



