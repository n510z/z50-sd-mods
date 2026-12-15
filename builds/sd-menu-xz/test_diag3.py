"""XZ DIAG 3. Use the real ARM handler, not a shutter stub. The scheduler and
arrival of JPEG files are independent fixtures, not evidence of physical capture."""
import sys
from pathlib import Path
task=sys.argv[1]
src=Path('test_card_settings.py').read_text().split('if old and not prior:')[0]
src=src.replace("Path('report/real-settings')","Path('report/diag3')").replace("Path('diag2/LUTTEST.NKA')","Path('diag3/LUTTEST.NKA')")
src=src.replace("up=photo(m)",r"""LOG=r'A:\MODS\LOGS\LUT00001.TXT'
if task=='mixed':
 m.files[LOG]=b'prior log'
 LOG=LOG.replace('01.TXT','02.TXT')
up=photo(m)""")
# Carry over the actual firmware dispatcher used in the no-photo reproduction.
handler=Path('replay_stop.py').read_text().split("# The same three")[1].split("''' + src[")[0]
src=src[:src.index("  m.files[FOLDER+")]+handler[handler.index('for page in'):]+src[src.index('u.hook_add(UC_HOOK_CODE,hook'):]
src=src.replace("def wait(m,n):",'''confirmed=[]
seen=set()
def wait(m,n):
 if m.waits[-1] in (25,50):m.word(0xc1817144,0)
 if m.waits[-1]==25 and keys and keys[-1]==0 and not m.svc.count('none'):
  manual_seen=[label for label in osd if 'PRESS SHUTTER' in label]
  k=len(confirmed)
  if task=='cancel' and manual_seen:m.keys('menu')
  if task=='mixed' and k==0 and not pulses:return
  auto_count=18 if task=='auto' else 2 if task=='mixed' else 0
  auto=(k<auto_count and len(pulses)>k)
  manual=(task in ('manual','mixed') and len(manual_seen)>max(0,k-auto_count))
  if auto or manual:
   assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0
   if manual:assert manual_seen[-1]=='PRESS SHUTTER %02d/18'%(k+1),manual_seen
   d=data(m)
   confirmed.append((d['name'],d['effect']&~64,sha(bytes(u.mem_read(0x20380000,0x6000)))))
   m.files[FOLDER+'DSC_%04d.JPG'%(129+k)]=b'jpeg fixture'
'''.replace(" and not m.svc.count('none')",""))
recycle_src=Path('test_lut.py').read_text().split('from xx_lab import *')[1].split('up,stock,h=fixture(m)')[0]
src=src.replace('up=photo(m)',recycle_src+'\nup=photo(m)')
exec(src)
assert wake==keys and wake[:2]==[0x80000000,0]
assert wake[2:]==[0x80000000,0xc0000000,0x80000000,0]*len(pulses)
assert 'BASE DSC_0128.JPG' in log and 'RESTORED LUT07.Z3D' in log and 'KEY COPIED OFF' in log
assert 'KEY NOT SEEN' not in log
if task in ('auto','mixed','manual'):
 assert len(confirmed)==18 and 'DONE 18' in osd
 assert len(pulses)==dict(auto=18,mixed=3,manual=1)[task]
 assert len(set(confirmed[i][2] for i in [0,1,2,*range(7,18)]))==14
 assert [x[1] for x in confirmed[3:7]]==[5,6,1,2]
 assert [x[0] for x in confirmed[:3]]==['OFF','SUNSET.Z3D','ARCTIC.Z3D']
else:
 assert len(pulses)==1 and not confirmed
 assert ('STOP NO NEW JPEG' if task=='timeout' else 'CANCEL') in log
assert set(m.written)=={LOG} and m.osd()==m.camera_picture
(D/(task+('-staged' if staged else '-card')+'.json')).write_text(json.dumps(dict(fw=sha(raw),app=sha(app),scenario=task,log=log,display=osd,events=wake,fixture_files=len(confirmed),physical=False),indent=1))
