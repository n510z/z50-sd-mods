"""Replay USB transitions using synthetic subsets of pending FHD resources."""
from pathlib import Path
import itertools
exec(compile(Path('test_deferred.py').read_text().split('cases=[]')[0],'test_deferred.py','exec'))
labels={8:['request','active','tall','map'],9:['imp','ring','preview','capacity'],12:['deferred','busy1b','wait1c','wait1d'],13:['pool1c','pool1d','busy2d','busy2e']}
data=[json.loads(x) for x in (p/'report/switch-usb-20261216-005713.jsonl').read_text().splitlines()]
def actual(phase):
 return next({k:[x[key] for key in keys] for k,keys in labels.items()} for x in data if x['phase']==phase and (phase!='return' or x['busy1b']))
mid,end=actual('return'),actual('return-stable')
for a,v in [(REQ,MAGIC),(ACT,MAGIC),(OG25,0),(WIDE,0),(GUARD,0x55555555)]:c.word(a,v)
c.write(0xc24e96fc,struct.pack('<III',2,4,0))
cases=[]
mandatory=[27]
possible=sorted(set(records(fw,TAB[2]))-{27,45,46})
def run(held):
 switch(2,TAB[2])
 busy.update(held)
 c.write(RAM,struct.pack('<III',3,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 m=snapshot()
 busy.clear()
 if held:c.call(0x101222e2,(27,))
 f=snapshot()
 assert not c.read_word(FLAG)
 slots=getring(60)
 result=dict(held=[hex(i) for i in held],mid=m,stable=f,slots=slots,display=label(),match_mid=m==mid,match_final=f==end)
 if len(held)<=3 and set(held)<={27,28,29}:print(result,flush=True)
 return result
for n in range(len(possible)+1):
 for extra in itertools.combinations(possible,n):cases.append(run(mandatory+list(extra)))
matches=[x['held'] for x in cases if x['match_mid'] and x['match_final']]
common=sorted(set.intersection(*(set(x) for x in matches))) if matches else []
print(len(cases),len(matches),common,matches[:2])
(p/'report/replay-xh.json').write_text(json.dumps(dict(sha256=meta['sha256'],source='switch-usb-20261216-005713.jsonl',physical=False,assumptions='Single transition, 1B busy, 2D and 2E available, no partial release before USB sample. Backend and timing simulated.',matched=len(matches),common=common,observed=[mid,end],cases=cases),indent=1))
