from pathlib import Path
import sys,json
installed='--sd' in sys.argv
sys.argv.insert(1,'odd')
src=Path('video_lab.py').read_text(encoding='utf-8-sig')
src=src[:src.index("if '--sd' not in sys.argv:")]+"""
kit=Path('cal3/card')
for f in kit.rglob('*'):
 if f.is_file():
  k='A:'+chr(92)+str(f.relative_to(kit))
  if not installed:m.files[k]=f.read_bytes()
  assert m.files[k]==f.read_bytes(),k
"""+src[src.index('u=m.u'):]
exec(src)
assert len(rows)==18,rows
print('start',data(m),list(rows),flush=True)
assert data(m)['effect']&~64==0 and not data(m)['blocked']
u.mem_map(0xed733000,0x100000)
def wait(cam,n):
 if cam.waits[-1]==24:cam.keys()
 else:
  if cam.waits[-1]==30 and cam.events and cam.events[0]=='ok':cam.label=cam.text(0)
  cam.script(cam,n)
def pick(keys=()):
 m.on_wait=None;m.word(REQ,0);m.word(0xd0395ee0,0);m.word(0xd0395ee4,0);m.keys()
 assert not click(m) and m.word(REQ)==0x3145564c,hex(m.word(REQ))
 m.on_wait=wait
 assert not m.menu(*keys,'ok')
 assert not m.position and not m.word(s+0x1364)
 m.on_wait=None
 return data(m)
def testname(i):
 q=data(m)
 if not i:
  assert q['effect']&~64==0,q
  return
 name='ZC%02d'%i
 assert q['name']==name+'.Z3D' and q['slot'] in (3,4) and not q['blocked'],q
 assert bytes(u.mem_read(d+816*(q['slot']-3),816))==m.files['A:\\MODS\\LUTS\\'+name+'.D4P']
order=[*range(3,18),1,2,0]
result={}
for i in order:
 q=pick(['right'])
 print('selection',i,q['name'],getattr(m,'label',''),q['effect'],flush=True)
 testname(i)
 for mode in (1,0,1):
  select_mode(m,mode)
  up(movie=mode,reset=False)
  testname(i)
  assert m.word(d+0x66c)==(15 if i else 0)
  key='%d/%02d'%(mode,i)
  ck=sha(b''.join(capture()))
  assert key not in result or ck==result[key]
  result[key]=ck
 if i==15:saved=dict(m.files)
for mode in ('0/','1/'):assert len(set(v for k,v in result.items() if k.startswith(mode)))==18
for mode in (0,1):
 select_mode(m,mode);up(movie=mode,reset=False)
 pick(['left','left']);testname(1)
 pick(['right','right']);testname(0)
for snapshot,i in [(saved,15),(dict(m.files),0)]:
 for mode in (0,1):
  other,_=make(1,config=False);other.files=dict(snapshot)
  other.u.mem_map(0xed733000,0x100000)
  select_mode(other,mode)
  send,_,_=fixture(other)
  send(movie=mode)
  other.word(0xc180afc8,tmp+32);other.on_wait=None
  assert launch(other)
  if not data(other).get('attempt'):other.parse()
  restored=data(other)
  print('reboot',mode,i,restored,flush=True)
  if i:assert restored['name']=='ZC15.Z3D' and restored['effect']&~64 and not restored['blocked']
  else:assert restored['effect']&~64==0
assert all(k.endswith('.CFG') for k in m.written)
Path('cal3/'+('installed-picker' if installed else 'picker')+'.json').write_text(json.dumps(dict(fw=sha(raw),hashes=result,files={str(p.relative_to(kit)):sha(p.read_bytes()) for p in kit.rglob('*') if p.is_file()}),indent=1))
