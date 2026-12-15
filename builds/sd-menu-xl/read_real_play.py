from inspect_xl import *
import monitor
p=D/'report/physical-play-20261216-012607'
dst=p/datetime.datetime.now().strftime('session-%H%M%S')
dst.mkdir()
print(dst,flush=True)
with camera() as cam:
 c=lc.Cam(cam);info=cam.device_info()
 assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
 bat=c.prop(0x5001);assert bat>=30
 print('battery',bat,flush=True)
 data={'battery':bat,'status':read(cam,0)}
 if data['status'][2]==1:
  data['rec']=read(cam,10)
  print(data,flush=True)
  if not data['rec'][0]:
   try:
    raw,h,a,b=monitor.receive(cam,1)
    (dst/'live.pkt').write_bytes(raw)
    data['live']=h
    print('live',h,flush=True)
    live=h,a,b
    saved=None
    if h['seq']:
     pkt,ph,w,v=monitor.receive(cam,0)
     (dst/'play.pkt').write_bytes(pkt)
     data['play']=ph
     saved=ph,w,v
     print('play',ph,flush=True)
    monitor.dashboard(saved or (h,None,None),live,'Nikon Z 50   /   USB   /   XL').save(dst/'camera.png')
   except Exception as e:
    data['error']=repr(e)
    print(data['error'],flush=True)
 (dst/'data.json').write_text(json.dumps(data,indent=2))
