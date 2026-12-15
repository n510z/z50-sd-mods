# SPDX-License-Identifier: GPL-3.0-or-later
"""Run from this directory. ARM image in Unicorn, synthetic RTOS, ISP and LCD."""
from xx_lab import *
u=m.u
u.mem_map(0xed733000,0x100000)
mode=int('--photo' not in sys.argv)
select_mode(m,mode)
m.on_wait=None
up,stock,h=fixture(m)
m.word(0xc180afc8,tmp+32)
assert m.parse()>0
up(movie=mode)
s=m.word(state+4)
d=m.word(s+0x1334)
def run(case):
 m.on_wait=None;m.keys()
 m.word(REQ,0);m.word(0xd0395ee0,0);m.word(0xd0395ee4,0)
 before=data(m)
 oldfiles={k:v for k,v in m.files.items() if k.endswith('.CFG')}
 m.word(0xc180afc8,0)
 assert not click(m) and m.word(REQ)==0x3145564c,hex(m.word(REQ))
 ticks=0;hist=[]
 def wait(cam,n):
  nonlocal ticks
  delay=cam.waits[-1]
  if delay!=30:
   cam.keys(); return
  ticks+=1
  label=cam.text(14)
  if not hist or hist[-1][-1]!=label:
   hist.append([ticks,label]);print(case,ticks,label,hex(m.word(d+0x66c)),hex(m.word(s+0x1350)),flush=True)
  if ticks==2:cam.keys('right')
  elif ticks==6:cam.keys('ok')
  elif case=='cancel' and ticks==12:cam.keys('menu')
  elif case=='late' and ticks==350:m.word(0xc180afc8,tmp+32);cam.keys()
  elif case=='late' and ticks==370:cam.keys('ok')
  elif ticks>416:raise AssertionError('no timeout')
  else:cam.keys()
 m.on_wait=wait
 assert not m.menu(),data(m)
 m.on_wait=None
 print('exit',ticks,data(m),flush=True)
 assert not m.position and not m.word(s+0x1364) and 0x34ec not in m.live.values()
 assert any('LOADING ISP' in r[1] for r in hist),hist
 assert ticks>=12
 if case=='late':
  assert ticks==370 and any(350<t<370 and 'ISP READY' in k for t,k in hist),hist
  assert data(m)['name']=='ZC03.Z3D'
  assert m.word(d+0x66c)==15 and m.word(d+0x2694)==m.word(s+0x1350)
 else:
  assert ticks==12 if case=='cancel' else 399<=ticks<=410
  assert data(m)['name']==before['name']
  assert oldfiles=={k:v for k,v in m.files.items() if k.endswith('.CFG')}
 return dict(case=case,ticks=ticks,labels=hist,after=data(m))
results=[run(k) for k in ('cancel','timeout','late')]
Path('report/early-'+str(mode)+'.json').write_text(json.dumps(dict(fw=sha(raw),mode=mode,results=results),indent=2))
print('PASS',mode)

