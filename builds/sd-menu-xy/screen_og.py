from xx_lab import *
from test_library import SETUP
from test_wz import og
from test_apps_s140 import ALPHA,COLOR
for p in (sd/'MODS/CONFIG').glob('*.CFG'):
 m.files['A:\\'+str(p.relative_to(sd))]=p.read_bytes()
m.u.mem_map(0xed733000,0x100000)
select_mode(m,1)
m.on_wait=None
assert launch(m)
print('boot',data(m))
m.on_wait=m.script
og(m,{})
def capture(section,label,*events):
 root=mount(section)
 print('enter',root)
 m.call(root[label])
 print('request',hex(m.word(REQ)))
 assert m.word(REQ)&0xffff0000==0x53440000
 m.word(0xd0395ee4,0)
 assert m.menu(*events)==0
 for k in events:
  if k.startswith('@'):print(k,' / '.join(s for s in m.shots[k] if s))
prefix='@two-'+build.EG.stem
capture(VIDEO,'VIDEO PROFILES',prefix,'down',prefix+'-30','menu')
assert list(mount(FRAME))==['OG 3840x2560 25p','OG 3216x2160 30p']
for k in (prefix,prefix+'-30'):
 lines=m.shots[k]
 assert '3840X2560' in lines[3] and '3216X2160' in lines[4] and not ''.join(lines[5:12]).strip()
 assert '4096' not in str(lines)
