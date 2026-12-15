from inspect_xl import *
from monitor import receive,dashboard,Busy
P=D/'report/physical-play-20261216-012607'/datetime.datetime.now().strftime('watch-%H%M%S')
P.mkdir()
print(P,flush=True)
start=time.monotonic()
def stamp():return round(time.monotonic()-start,4)
with (P/'events.jsonl').open('x') as f,camera() as cam:
 c=lc.Cam(cam);assert cam.device_info()['model'].strip()=='Z 50'
 end=stamp()+85;last=-1;pic=None;index=0;lastmode=None
 while stamp()<end:
  if index%18==0:
   bat=c.prop(0x5001)
   if bat is None or bat<30:break
  row=dict(t=stamp(),battery=bat,idx=index)
  mode=read(cam,0)[2];row['mode']=mode
  if mode!=lastmode:print('MODE',stamp(),mode,flush=True);lastmode=mode
  if index%7==0:row['events']=movie_events(c)
  if mode==1:
   try:
    status=read(cam,10)
    row['status']=status
    if not status[0] and not status[1]:
     raw,h,a,b=receive(cam,1)
     live=h,a,b
     row['live']=h
     if index%6==0:
      (P/('view-%04d.pkt'%index)).write_bytes(raw)
      dashboard(pic or (h,None,None),live,'Nikon Z 50   /   USB    %.1f s'%stamp()).save(P/'screen.png')
     if h['seq'] and h['seq']!=last:
      pkt,ph,w,v=receive(cam,0)
      if ph['seq']!=last:
       last=ph['seq'];pic=ph,w,v
       (P/('play-%06d.pkt'%last)).write_bytes(pkt)
       dashboard(pic,live,'Nikon Z 50   /   USB   /   PLAY').save(P/('play-%06d.png'%last))
       row['play']=ph
       print('PLAY',last,flush=True)
       end=min(end,stamp()+9)
   except (Busy,RuntimeError) as e:row['pause']=repr(e)
  print(json.dumps(row),file=f,flush=True)
  index+=1;time.sleep(.18)
 print('finished',last,index,flush=True)
 if read(cam,0)[2]==1:
  latest=list(movies(cam))[-1]
  (P/'latest.json').write_text(json.dumps(latest,indent=2))
  print(latest)
