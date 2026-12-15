# SPDX-License-Identifier: GPL-3.0-or-later
"""Simulate REC / a mode switch racing an OK press on a pending profile."""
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
def run(case):
 m.on_wait=None;m.keys()
 select_mode(m,mode)
 m.word(REQ,0);m.word(0xd0395ee0,0);m.word(0xd0395ee4,0)
 old=data(m)
 oldfiles={k:v for k,v in m.files.items() if k.endswith('.CFG')}
 m.word(0xc180afc8,tmp+32 if case=='reopen' else 0)
 assert not click(m) and m.word(REQ)==0x3145564c,hex(m.word(REQ))
 ticks=0;hist=[]
 def wait(cam,n):
  nonlocal ticks
  if cam.waits[-1]!=30:cam.keys();return
  ticks+=1
  label=cam.text(14)
  if not hist or hist[-1][-1]!=label:
   hist.append([ticks,label]);print(case,ticks,label,flush=True)
  if ticks==2:cam.keys('right')
  elif ticks==10:
   if case=='rec':cam.u.mem_write(0xc18c0609,bytes([1]))
   if case=='mode':cam.word(0xc24df5f4,1-mode)
   cam.keys('ok')
  elif ticks>16:raise AssertionError('exit failed')
  else:cam.keys()
 m.on_wait=wait
 rc=m.menu()
 m.on_wait=None
 m.u.mem_write(0xc18c0609,bytes([0]))
 print('exit',rc,ticks,data(m),flush=True)
 assert not m.position and not m.word(s+0x1364) and 0x34ec not in m.live.values()
 assert ticks==10
 if case=='reopen':
  assert not rc and 'ISP READY' in hist[-1][1]
  assert data(m)['name']=='ZC03.Z3D' and m.word(d+0x66c)==15
 else:
  assert 'LOADING ISP' in hist[-1][1]
  assert data(m)['name']==old['name'] and data(m)['generation']==old['generation']
  assert oldfiles=={k:v for k,v in m.files.items() if k.endswith('.CFG')}
 return dict(case=case,ticks=ticks,rc=rc,labels=hist,after=data(m))
results=[run(k) for k in ('rec','mode','reopen')]
Path('report/early-cancel-'+str(mode)+'.json').write_text(json.dumps(dict(fw=sha(raw),mode=mode,results=results),indent=2))
print('PASS',mode)
