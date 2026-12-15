from log_xl import *
p=D/'report/physical-play-20261216-012607'
with camera() as cam:
 c=lc.Cam(cam)
 assert cam.device_info()['model'].strip()=='Z 50'
 b=c.prop(0x5001);assert b>=30
 def snap():
  st=dict(battery=b,mode=read(cam,0)[2],props={hex(k):c.prop(k,4) for k in [0xd1a6,0xd1f0,0xd1a2,0xd0a0,0xd0a4,0xd0a7]})
  if st['mode']==1:
   for k in [8,10,11]:st.update(zip(labels[k],read(cam,k)))
  return st
 now=snap()
 data,rc=cam.read(0x1014,(0xd1a6,))
 doc=dict(state=now,descriptor=data[:48].hex(),rc=rc)
 print(doc,flush=True)
 if now['mode']==0 and now['props']['0xd1a6']==0 and now['props']['0xd1a2']==0 and now['props']['0xd1f0']==0 and rc[0]==0x2001 and data[:5]==bytes.fromhex('a6d1020001'):
  c.set_prop(0xd1a6,1)
  time.sleep(1.3)
  doc['after']=snap();print(doc['after'])
 (p/datetime.datetime.now().strftime('selector-%H%M%S.json')).write_text(json.dumps(doc,indent=2))
