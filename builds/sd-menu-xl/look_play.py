from inspect_xl import *
import monitor
out=D/'report'/datetime.datetime.now().strftime('physical-play-%Y%m%d-%H%M%S')
out.mkdir()
print(out,flush=True)
def save(k,d):
 (out/(k+'.json')).write_text(json.dumps(d,indent=2))
 print(k,str(d)[:660],flush=True)
with camera() as cam:
 c=lc.Cam(cam);info=cam.device_info()
 b=c.prop(0x5001)
 save('connection',dict(battery=b,model=info['model'],version=info['version'],op94ff=0x94ff in info['operations']))
 assert b>=30 and info['model'].strip()=='Z 50' and info['version']=='V2.60'
 save('mode',read(cam,0))
 st=state(cam);save('state',st)
 assert not st['rec']
 try:
  raw,h,a,b=monitor.receive(cam,1)
  (out/'live.pkt').write_bytes(raw)
  save('live',h)
  live=h,a,b
  saved=None
  if h['seq']:
   pkt,ph,w,v=monitor.receive(cam,0)
   (out/'play.pkt').write_bytes(pkt)
   save('play',ph)
   saved=ph,w,v
  monitor.dashboard(saved or (h,None,None),live,'Nikon Z 50   /   USB   /   XL').save(out/'camera.png')
 except Exception as e:
  save('usb-error',dict(reason=repr(e)))
 mm=list(movies(cam))
 save('last-movies',mm[-3:])
 save('after',dict(battery=c.prop(0x5001),rec=read(cam,10),events=movie_events(c)))
