# SPDX-License-Identifier: GPL-3.0-or-later
"""Use --xz with the original XZ bench. Without flag test the YA candidate."""
from pathlib import Path
import sys,os
root=Path(__file__).resolve().parent
if '--xz' in sys.argv:
 ws=Path(os.environ.get('Z50_WORKSPACE',str(root.parent/'ws')))
 sys.path.insert(0,str(ws/'open+lut/sd-menu-xz'))
from xx_lab import *
m.u.mem_map(0xed733000,0x100000)
mode=int('--photo' not in sys.argv)
select_mode(m,mode)
m.on_wait=None
up,stock,h=fixture(m)
m.word(0xc180afc8,tmp+32)
assert m.parse()>0
up(movie=mode)
s=m.word(state+4)
d=m.word(s+0x1334)
m.word(0xc180afc8,0)
assert not click(m) and m.word(REQ)==0x3145564c
m.word(0xd0395ee4,0)
ticks=0;hist=[]
def wait(cam,n):
 global ticks
 if cam.waits[-1]!=30:cam.keys();return
 ticks+=1
 label=cam.text(14)
 if not hist or hist[-1][-1]!=label:
  hist.append([ticks,label]);print(hist[-1],flush=True)
 if ticks==2:cam.keys('right')
 elif ticks==350:m.word(0xc180afc8,tmp+32);cam.keys()
 elif ticks==380:cam.keys('menu')
 elif ticks>385:raise AssertionError('failed to cancel')
 else:cam.keys()
m.on_wait=wait
assert not m.menu()
assert ticks==380 and data(m)['generation']==0
tag='xz' if '--xz' in sys.argv else 'ya'
if tag=='xz':
 assert sha(raw)=='c1679c641ab17ac2ed6e6fb28cd711f0f1c288fbbe24a642b6a643a0314b7a55'
 assert 'WAIT ISP4' in hist[-1][1]
else: assert 'YA ISP READY' in hist[-1][1] and 350<hist[-1][0]<=355
(root/'report'/('early-ab-'+tag+'-'+str(mode)+'.json')).write_text(json.dumps(dict(fw=sha(raw),mode=mode,labels=hist,restore=350,cancel=ticks,after=data(m)),indent=2))
print('PASS',tag,mode)
