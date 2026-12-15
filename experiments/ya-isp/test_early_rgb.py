# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproduce late arrival of RGB register banks while HS is available."""
from xx_lab import *
u=m.u
u.mem_map(0xed733000,0x100000)
mode=int('--photo' not in sys.argv)
select_mode(m,mode)
m.on_wait=None
up,stock,h=fixture(m)
m.word(0xc180afc8,tmp+32)
# The initial native configuration arrives before the first SD scan.
up(movie=mode)
assert m.parse()>0
s=m.word(state+4)
d=m.word(s+0x1334)
rgb=0x203849f0
base=bytes(m.u.mem_read(rgb,0x320))
def capture():return sha(b''.join(bytes(m.u.mem_read(0x20380000+off,n)) for off,n in [(0xb00,20),(0x1400,768),(0x49f0,800),(0x5544,1032)]))
original=capture()
for o in (0x664,0x668,0x66c,0x2694):m.word(d+o,0)
assert not m.word(s+0x136c)
m.u.mem_write(rgb,bytes(len(base)))
m.word(REQ,0);m.word(0xd0395ee0,0);m.word(0xd0395ee4,0)
assert not click(m) and m.word(REQ)==0x3145564c
hist=[];ticks=0
def wait(cam,n):
 global ticks
 if cam.waits[-1]!=30:cam.keys();return
 ticks+=1
 label=cam.text(14)
 if not hist or hist[-1][-1]!=label:
  hist.append([ticks,label]);print(ticks,label,hex(m.word(d+0x66c)),hex(m.word(s+0x1350)),hex(m.word(d+0x664)),flush=True)
 if ticks==2:cam.keys('right')
 elif ticks==5:cam.keys('ok')
 elif ticks==35:
  assert not m.word(d+0x664) and not m.word(s+0x136c)
  m.u.mem_write(rgb,base)
  cam.keys()
 elif ticks==45:cam.keys('ok')
 elif ticks>48:raise AssertionError('failed to recover')
 else:cam.keys()
m.on_wait=wait
assert not m.menu()
assert ticks==45 and any(35<t<45 and 'ISP READY' in k for t,k in hist)
assert data(m)['name']=='ZC03.Z3D'
assert m.word(d+0x66c)==15 and m.word(d+0x2694)==m.word(s+0x1350)
assert capture()!=original
Path('report/early-rgb-'+str(mode)+'.json').write_text(json.dumps(dict(fw=sha(raw),mode=mode,labels=hist,after=data(m),stock=original,graded=capture()),indent=2))
print('PASS',mode)

