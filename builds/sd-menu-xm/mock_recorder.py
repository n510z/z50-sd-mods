"""Offline replay of the measured XM USB command order and fallback cleanup."""
from pathlib import Path
from unittest.mock import patch
from contextlib import nullcontext
import tempfile,json,sys
import record_og30_xm as t
d=Path('report/play-20261216-091727/xm-og30')
rows=[json.loads(x) for x in next(d.glob('session-*.jsonl')).read_bytes().splitlines()]
states=[r for r in rows if r['kind'] in ('initial','fhd','ready')]
class Fake:
 def __init__(self,case):
  self.case=case;self.commands=[];self.props={0xd1f0:0,0xd0a0:0,0x5001:35};self.rec=0;self.t=0
 def monotonic(self):return self.t
 def sleep(self,dt):self.t+=dt
 def prop(self,key):return self.props[key]
 def set_prop(self,key,v):self.commands.append([hex(key),v]);self.props[key]=v
 def device_info(self):return dict(model='Z 50',version='V2.60')
 def send(self,op):
  self.commands.append(hex(op))
  assert self.props[0xd1f0]==1 and self.props[0xd0a0]==0
  self.rec=int(op==0x920a and self.case!='reject')
  return (0xa004 if self.case=='reject' else 0x2001),()
 def read(self,cam,k):
  assert k in (10,11)
  q=11 if self.case=='backlog' and self.rec else 6
  return (self.rec,0,q,q) if k==10 else (int(self.t*30),2,5,0)
results={}
for case in ['normal','backlog','reject','wrong-map']:
 c=Fake(case)
 seq=iter([{k:v for k,v in r.items() if k not in ['kind','t','lut','journal','events']} for r in states])
 def state(cam):
  x=next(seq)
  if case=='wrong-map':x['map']=0
  return x
 with tempfile.TemporaryDirectory() as folder,patch.object(t.lc,'Cam',lambda a:a),patch.object(t.xm,'journal',lambda a:{}),patch.object(sys,'argv',['test','--record-65s']),patch.multiple(t,D=Path(folder),state=state,read=c.read,read_lut=lambda _:None,handles=lambda _:set(),storage=lambda _:[dict(free=1e10)],movie_events=lambda _:[],time=c,camera=lambda:nullcontext(c)):
  try:t.main()
  except AssertionError:
   if case!='wrong-map':raise
 assert c.commands==[['0xd1f0',1],['0xd0a0',7],['0xd0a0',0]]+([] if case=='wrong-map' else ['0x920a'] if case=='reject' else ['0x920a','0x920b'])+[['0xd1f0',0]]
 results[case]=c.commands
(d/'mock-recorder.json').write_text(json.dumps(results,indent=2))
print('PASS',list(results))
