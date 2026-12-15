"""Run the menu against a read-only snapshot of the exact SD settings.
The camera services and shutter are simulated. All writes go to a Python dict."""
from pathlib import Path
import sys
source=Path('test_batch.py').read_text()
setup=source[:source.index('def run(')].replace('names[:24]','names[:48]').replace('0x220*24','0x220*48')
exec(setup)
from pathlib import Path
D=Path('report/real-settings').resolve()
D.mkdir(exist_ok=True)
assert '--sd' in sys.argv
old='--old' in sys.argv
staged='--staged' in sys.argv
prior='--prior' in sys.argv
case='previous' if old else 'staged' if staged else 'installed'
if prior:case+='-before-view'
m,mount=make(1,config=False)
m.files={'A:'+chr(92)+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file()}
for p in (sd/'DCIM/100NZ_50').glob('*'):
 if p.is_file():m.files[FOLDER+p.name]=b'old'
for p in (sd/'MODS/CONFIG').glob('*.CFG'):
 (D/p.name).write_bytes(p.read_bytes())
if prior:
 for p in Path('kit/MODS/CONFIG').glob('*.CFG'):m.files['A:'+chr(92)+str(p.relative_to('kit'))]=p.read_bytes()
if staged:m.files[r'A:\MODS\APPS\LUTTEST.NKA']=Path('diag2/LUTTEST.NKA').read_bytes()
app=m.files[r'A:\MODS\APPS\LUTTEST.NKA']
up=photo(m)
up(movie=0)
u=m.u
s=m.word(state+4)
before=data(m)
print(case,sha(app),before,flush=True)
assert before['effect']==(24 if prior else 88) and before['generation']==(23 if prior else 24) and before['name']=='LUT07.Z3D'
m.word(0xd0395ee4,0)
if not any(lo<=0x101acc7a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(0x101ac000,4096)
pulses=[];keys=[];osd=[]
def hook(u,addr,size,_):
 assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0
 key=m.word(m.word(u.reg_read(UC_ARM_REG_R0)+4))&0xc0000000
 keys.append(key)
 if key==0xc0000000:
  assert keys[-2]==0x80000000
  d=data(m)
  assert (d['effect']&64)==(before['effect']&64) and not d['effect']&128 and not d['blocked']
  assert m.word(s+0x136c)==d['effect']
  pulses.append([d['name'],d['effect'],sha(bytes(u.mem_read(0x20380000,0x6000)))])
  m.files[FOLDER+'DSC_%04d.JPG'%(125+len(pulses))]=b'jpeg'
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,hook,None,begin=0x101acc7a,end=0x101acc7a)
def wait(m,n):
 if m.waits[-1]==50 and 'AUTO LUT' in m.text(5):
  status=m.text(6)[1:29].strip()
  if status not in osd:osd.append(status)
  return
 if not keys and m.events and m.waits[-1] not in [24,25]:m.script(m,n)
m.on_wait=wait
assert m.call(mount(SETUP)['APPS'])==0
m.word(0xd0395ee0,0x314e5552)
rc=m.menu('down','ok')
log=m.written.get(LOG,b'').decode()
after=data(m)
print('return',hex(rc),'pulses',len(pulses),'display',osd,'after',after,'log',repr(log[-95:]),flush=True)
assert not m.position and (not keys or keys[-1]==0)
assert after['name']==before['name'] and (after['effect']&64)==(before['effect']&64) and after['generation']==before['generation']
assert not set(m.written)-{LOG}
if old and not prior:
 assert not keys and not m.written
else:
 assert len(pulses)==18 and 'DONE 18' in log and 'RESTORED LUT07.Z3D' in log
 assert [p[0] for p in pulses[:3]]==['OFF','SUNSET.Z3D','ARCTIC.Z3D']
 print('profile / effect / sparse register digest',[(p[0],p[1],p[2][:7]) for p in pulses])
 # Direct bank covers the 13 D4P LUTs and OFF. The four NKC styles use
 # the separate Nikon tone curve path, exercised by test_tone.py.
 assert len(set(pulses[i][2] for i in [0,1,2,*range(7,18)]))==14
 assert [p[1]&~64 for p in pulses[3:7]]==[5,6,1,2]
 if not old:assert 'DONE 18' in osd
(D/(case+'.json')).write_text(json.dumps(dict(app=sha(app),fw=sha(raw),start=before,end=after,display=osd,log=log,shots=pulses,physical_capture=False),indent=2))
