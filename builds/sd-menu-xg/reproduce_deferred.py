"""Reproduce the observed intermediate 1B/2D/2E mixture offline. No camera I/O."""
from pathlib import Path
p=Path(__file__).resolve().parent
fixture=(p/'test_switch.py').read_text().split('m,mount=lab.prepare')[0]
# Only change the return of the release service during the teardown pass.
# The native ARM manager performs all table choices and retry logic.
fixture=fixture.replace(' setr(r0,1)\n setr(UC_ARM_REG_PC',' setr(r0,int(not (pc==0x100e4ee2 and a in busy and reg(UC_ARM_REG_LR)==0x10121e2b)))\n setr(UC_ARM_REG_PC')
busy=set()
exec(compile(fixture,str(p/'test_switch.py'),'exec'))
doc=D/'report'/'og30-20261216-one'
keys=['map','imp','ring','preview','capacity']
def view():
 return [c.read_word(k) for k in (COOKIE,BASES+108,BASES+180,BASES+184,PM+104*45+8)]
usb=[json.loads(v) for v in (D/'report'/'switch-usb-20261216-003003.jsonl').read_text().splitlines()]
expected=[[d[k] for k in keys] for d in usb if d['phase']=='return']
tests=[]
for held in [None,27,45,46]:
 switch(2,TAB[2])
 c.word(REQ,MAGIC)
 c.word(ACT,MAGIC)
 c.word(OG25,0)
 c.word(WIDE,0)
 c.word(GUARD,0x55555555)
 c.write(0xc24e96fc,struct.pack('<III',2,4,0))
 if held:busy.add(held)
 c.write(RAM,struct.pack('<III',3,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 a=view();pending=c.read_word(FLAG)
 busy.clear()
 if held:
  assert pending==1
  assert c.call(0x101222e2,(held,))==1
 b=view()
 assert not c.read_word(FLAG)
 assert regions==records(fw,T if held else TW)
 counts=getring(60)
 print('held',held,'transition',list(map(hex,a)),list(map(hex,b)),counts,a==expected[0],b==expected[-1],flush=True)
 tests.append(dict(held=held,intermediate=a,stable=b,pending=pending,slots=counts,match_first=a==expected[0],match_last=b==expected[-1]))
assert [r['held'] for r in tests if r['match_first'] and r['match_last']]==[27]
(doc/'deferred.json').write_text(json.dumps(dict(sha256=meta['sha256'],fields=keys,measured=[expected[0],expected[-1]],synthetic=tests),indent=2))
