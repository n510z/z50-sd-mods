"""Run the exact XJ bytes for teardown, layout selection, conflict checking,
retry and ring setup. Only hardware/RTOS service results are synthetic."""
from pathlib import Path
p=Path(__file__).resolve().parent
busy=set()
exec(compile((p/'test_switch.py').read_text().split('m,mount=lab.prepare')[0],str(p/'test_switch.py'),'exec'))
assert sha256(fw).hexdigest()==meta['sha256']
xg=json.loads((p.parent/'sd-menu-xg/report/og30-20261216-one/deferred.json').read_text())
assert xg['measured'][0][1]==records(fw,TAB[2])[27][4]
assert xg['measured'][-1][4]==records(fw,T)[45][1]
def check_regions():
 areas=sorted((v[4],v[4]+v[1],k) for k,v in regions.items() if v[4] and v[1])
 for (_,end,a),(start,_,b) in zip(areas,areas[1:]):
  assert end<=start,('overlap',hex(a),hex(b),hex(end),hex(start),busy)
def snapshot():
 check_regions()
 return {k:status(k) for k in (8,9,12,13)}
def label():
 setr(r6,30)
 t.run(0x11e18d60,0x11e1fa36)
 return bytes(u.mem_read(reg(r8),11)).decode()
def go(target,held,delay,expect):
 busy.update(held)
 c.write(RAM,struct.pack('<III',target,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 mid=snapshot()
 if 27 in held and target==3:
  assert mid[12]==[1,1,1,1] and mid[13][:2]==[0,0],mid
  assert label()=='OG30 RETRY '
 if held:
  assert c.read_word(FLAG)==1
  for _ in range(delay):
   c.call(0x101222e2,(held[0],))
   assert snapshot()==mid
  busy.clear()
  assert c.call(0x101222e2,(held[0],))==1
 assert c.read_word(FLAG)==0
 assert regions==records(fw,expect)
 final=snapshot()
 assert final[12]==[0]*4
 return dict(target=target,held=held,retries=delay,mid=mid,final=final)
cases=[]
for held,n in [((27,),0),((27,),1),((27,),8),((),0),((45,),2),((46,),2),((27,45),1),((27,46),2),((27,45,46),1)]:
 switch(2,TAB[2])
 for a,v in [(REQ,MAGIC),(ACT,MAGIC),(OG25,0),(WIDE,0),(GUARD,0x55555555)]:c.word(a,v)
 c.write(0xc24e96fc,struct.pack('<III',2,4,0))
 want=held in ((),(27,))
 case=go(3,held,n,TW if want else T)
 case.update(slots=getring(60),label=label())
 assert case['slots']==(60 if want else 48)
 assert case['label']==('XJ 2160 30P' if want else 'OG30 RETRY ')
 assert case['final'][8][-1]==(TAG if want else 0)
 cases.append(case)
 print(held,n,case['slots'],case['label'],flush=True)
 cases.append(go(2,(27,),2,TAB[2]))
for wide in [0,0x39303457]:
 c.word(OG25,0x3532474f)
 c.word(WIDE,wide)
 c.word(0xc24e9700,5)
 case=go(3,(27,),3,T)
 c.word(GUARD,0x52353247)
 case.update(slots=getring(60))
 assert case['slots']==(36 if wide else 40)
 cases.append(case)
 cases.append(go(2,(27,),1,TAB[2]))
 c.word(GUARD,0)
print('passed',len(cases))
(p/'report/deferred.json').write_text(json.dumps(dict(sha256=meta['sha256'],physical=False,passed=True,scope='Embedded ARM with synthetic release service, no sensor, encoder, RTOS or SD timing',observed_xg=xg['measured'],cases=cases),indent=2))
