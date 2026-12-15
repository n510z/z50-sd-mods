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
if '--legacy' in sys.argv:
 del m.files[r'A:\MODS\CONFIG\Z50B.CFG']
 print(mount(VIDEO),mount(FRAME))
 capture(SETUP,'SD ADD-ONS','down','@xx-legacy','menu')
 sys.exit()
prefix='@card-' if card_readback else '@xx-'
capture(VIDEO,'VIDEO PROFILES',prefix+'og','down',prefix+'og30','down',prefix+'tag','menu')
capture(SETUP,'SD ADD-ONS','down',prefix+'mods','right',prefix+'next','menu')
print('frame',mount(FRAME))


