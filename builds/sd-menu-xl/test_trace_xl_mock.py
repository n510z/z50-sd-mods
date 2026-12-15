"""Replay saved measurements with mock transport. No device or WPD session."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import nullcontext
import json,sys
import trace_xl as tr
folder=Path(__file__).resolve().parent/'report/og30-xl-one'
capture=[json.loads(x) for x in (folder/'capture.jsonl').read_text().splitlines()]
initial,ready=capture[:2]
restored=capture[-2]
class Clock:
 def __init__(self):self.now=0
 def monotonic(self):return self.now
 def sleep(self,d):self.now+=d
class Fake:
 def __init__(self,params):self.params=params;self.calls=[];self.app=0
 def device_info(self):return dict(model='Z 50',version='V2.60')
 def send(self,op):
  assert op==0x920a and not self.calls
  self.calls.append(op)
  return 0xa004,self.params
 def prop(self,k,*args):return self.app if k==0xd1f0 else 0
 def set_prop(self,k,v):assert k==0xd1f0;self.app=v
def run(params):
 fake=Fake(params)
 states=iter((initial,ready,restored))
 def state(cam):
  row=next(states)
  return {k:v for k,v in row.items() if k not in ('t','kind','lut','events')}
 with TemporaryDirectory() as td,patch.object(tr.lc,'Cam',lambda x:x),patch.object(sys,'argv',['mock','--once']),patch.multiple(tr,D=Path(td),time=Clock(),camera=lambda:nullcontext(fake),state=state,storage=lambda cam:[{'free':8e9}],movie_events=lambda c:[],read_lut=lambda _:None,handles=lambda _:set(),read=lambda cam,k:[0]*4):
  (Path(td)/'report').mkdir()
  tr.main()
  log=[json.loads(line) for line in (Path(td)/'report/og30-xl-one/capture.jsonl').read_text().splitlines()]
  ack=next(x for x in log if x['kind']=='ack')
  assert ack['params']==list(params) and ack['param_count']==len(params) and ack['code']=='0xa004'
  assert fake.app==0 and fake.calls==[0x920a] and log[-1]['handles']==[]
  try:tr.main()
  except FileExistsError:pass
  else:raise AssertionError('single-use directory check')
  return ack
if __name__=='__main__':
 results=[run(p) for p in ((),(0,))]
 (folder/'mock-logger.json').write_text(json.dumps(dict(physical=False,simulated_replies=results),indent=2))
 print('PASS',results)
