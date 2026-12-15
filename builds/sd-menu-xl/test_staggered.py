"""Staggered release regression for firmware bytes, emulated allocator backend."""
from pathlib import Path
import itertools
exec(compile(Path('test_deferred.py').read_text().split('cases=[]')[0],'test_deferred.py','exec'))
results=[]
for a,v in [(REQ,MAGIC),(ACT,MAGIC),(OG25,0),(WIDE,0),(GUARD,0x55555555)]:c.word(a,v)
c.write(0xc24e96fc,struct.pack('<III',2,4,0))
def exercise(src,dst):
 pools=sorted(records(fw,src))
 for n in [1,2]:
  for seq in itertools.permutations(pools,n):
   switch(2,TAB[2])
   if src!=TAB[2]:
    c.word(REQ,MAGIC if src==TW else 0)
    switch(3,src)
    c.word(REQ,MAGIC)
   busy.update(seq)
   c.write(RAM,struct.pack('<III',dst,0,0))
   assert c.call(0x10121d4a,(RAM,))==1
   check_regions()
   for k in seq:
    assert c.read_word(FLAG)==1 and c.read_word(0xc18db870+k*16)==1,(src,dst,seq,k)
    busy.remove(k)
    c.call(0x101222e2,(k,))
    check_regions()
   tab=TAB[2] if dst==2 else TW if 27 in seq and not {45,46}.intersection(seq) else T
   assert regions==records(fw,tab) and c.read_word(FLAG)==0,(src,dst,seq)
   results.append([hex(src),seq,hex(tab)])
 print(hex(src),'to',dst,'passed',len(pools)**2,flush=True)
for src,dst in [(TAB[2],3),(TW,2),(T,2)]:exercise(src,dst)
(p/'report/staggered.json').write_text(json.dumps(dict(sha256=meta['sha256'],physical=False,scope='Synthetic one/two pending pools released in sequence. Active intervals checked before and after every release pass.',passed=True,count=len(results),results=results)))
