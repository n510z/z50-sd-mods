"""Regression against all release groups consistent with the XH USB observation."""
from pathlib import Path
import itertools
exec(compile(Path('test_deferred.py').read_text().split('cases=[]')[0],'test_deferred.py','exec'))
ref=json.loads((p.parent/'sd-menu-xh-r2/report/replay-xh.json').read_bytes())
assert ref['sha256']=='9a6511b5af8d5e24b83253a8cbca0112011c407119ccafae564e320390096a7b'
hits=[[int(k,16) for k in x['held']] for x in ref['cases'] if x['match_mid'] and x['match_final']]
assert len(hits)==32
for a,v in [(REQ,MAGIC),(ACT,MAGIC),(OG25,0),(WIDE,0),(GUARD,0x55555555)]:c.word(a,v)
c.write(0xc24e96fc,struct.pack('<III',2,4,0))
out=[]
for group in hits:
 for order in ([group,group[::-1]] if len(group)>3 else itertools.permutations(group)):
  switch(2,TAB[2])
  busy.update(group)
  c.write(RAM,struct.pack('<III',3,0,0))
  assert c.call(0x10121d4a,(RAM,))==1
  mid=snapshot()
  assert mid[12]==ref['observed'][0]['12'] and mid[13]==ref['observed'][0]['13']
  assert mid[8][-1]==TAG and status(14)[:2]==[1,1]
  assert label()=='OG30 RETRY '
  phases=[]
  for k in order:
   assert c.read_word(FLAG)==1
   busy.remove(k)
   c.call(0x101222e2,(k,))
   check_regions()
   phases.append([k,label(),status(14)])
   if busy.intersection((27,28,29)):
    assert label()=='OG30 RETRY '
    if 45 in regions:assert getring(60)==48
  assert not c.read_word(FLAG) and regions==records(fw,TW)
  assert status(14)==[0,0,0x3e1fc00,0x220b000]
  assert getring(60)==60 and label()=='XL 2160 30P'
  out.append(dict(group=group,order=order,mid=mid,phases=phases,slots=60,stable=snapshot()))
print('XH matches',len(hits),'release orders',len(out),flush=True)
checks=[]
for addr in (0xc18dba40,0xc18dba44,PM+104*29+8):
 old=c.read_word(addr)
 c.word(addr,old^1)
 assert getring(60)==48 and label()=='OG30 RETRY '
 c.word(addr,old)
 checks.append(hex(addr))
for addr in (PM+104*28+4,PM+104*29+8,BASES+28*4):
 switch(2,TAB[2])
 old=c.read_word(addr)
 c.word(addr,old^1)
 busy.update([27,28,29])
 c.write(RAM,struct.pack('<III',3,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 assert c.read_word(COOKIE)==0 and label()=='OG30 RETRY '
 c.word(addr,old)
 busy.clear()
 c.call(0x101222e2,(27,))
 assert regions==records(fw,T)
 checks.append(hex(addr))
(p/'report/replay-xl.json').write_text(json.dumps(dict(sha256=meta['sha256'],physical=False,passed=True,reference=ref['sha256'],scope='Unicorn with simulated release service, all matching XH release groups. No hardware timing.',groups=len(hits),orders=len(out),negative=checks,cases=out),indent=1))
