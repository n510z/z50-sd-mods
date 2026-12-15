"""One requested OG25 REC/STOP, then monitor in the same WPD session. No size changes."""
from inspect_xl import *
from monitor import receive,dashboard,Busy
from s230_record import verdict
P=D/'report/physical-play-20261216-012607/rec-once'
P.mkdir()
start=time.monotonic()
def stamp():return round(time.monotonic()-start,4)
with (P/'events.jsonl').open('x') as f,camera() as cam:
 c=lc.Cam(cam)
 def emit(kind,**d):
  print(json.dumps(dict(t=stamp(),kind=kind,**d)),file=f,flush=True)
  if kind!='view':print(stamp(),kind,str(d)[:175],flush=True)
 info=cam.device_info()
 assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
 old=state(cam)
 emit('initial',**old,events=movie_events(c))
 assert old['battery']>=40 and storage(cam)[0]['free']>4000000000
 assert old['props']['0xd1a6']==old['props']['0xd0a0']==1 and old['props']['0xd1f0']==old['props']['0xd1a2']==old['props']['0xd0a7']==0
 assert old['active']==old['request']==0x3154474f and old['tall']==0x3532474f and old['rec']==old['error']==0
 assert old['capacity']==0x25464000 and not old['deferred'] and not old['map']
 r,st,a,b=receive(cam,1)
 emit('monitor',live=st)
 previous=handles(cam)
 try:
  c.set_prop(0xd1f0,1)
  time.sleep(.85)
  pre=state(cam)
  emit('ready',**pre)
  assert pre['props']['0xd1f0']==1 and pre['props']['0xd0a0']==1 and pre['props']['0xd0a4']==0 and pre['battery']>=40
  assert pre['rec']==pre['error']==0 and max(pre['depth'],pre['pending'])<10
  rows=[]
  try:
   code=cam.send(0x920a)[0]
   t=stamp()
   emit('rec',response=hex(code))
   while stamp()-t<1.95:
    rec,err,pen,dep=read(cam,10)
    avc=read(cam,11)
    rows.append([stamp()-t,dict(status=dict(rec=rec,error=err),pending=pen,depth=dep,avc=avc[:2])])
    emit('sample',status=rows[-1])
    if verdict(rows) or max(pen,dep)>=11 or (code!=0x2001 and stamp()-t>.6):break
    time.sleep(.13)
  finally:
   rec=read(cam,10)[0]
   if rec==1:emit('stop',response=hex(cam.send(0x920b)[0]))
   else:emit('already_stopped',rec=rec)
   for i in range(45):
    time.sleep(.1)
    if read(cam,10)[0]==0 and i>=4:break
 finally:
  if read(cam,10)[0]==0 and c.prop(0xd1f0)==1:c.set_prop(0xd1f0,0)
  time.sleep(.28)
  now=state(cam);emit('restored',**now,events=movie_events(c))
  assert now['props']['0xd1f0']==0 and not now['rec']
 emit('WATCH',added=sorted(handles(cam)-previous))
 end=stamp()+85;last=-1;pic=None;index=0;bad=0
 while stamp()<end:
  if index%12==0:
   bat=c.prop(0x5001)
   if bat is None or bat<30:break
  status=read(cam,10)
  if status[0]!=0 or status[1]!=0:break
  try:
   raw,h,a,b=receive(cam,1)
   live=h,a,b;bad=0
   if index%4==0:
    (P/('view-%04d.pkt'%index)).write_bytes(raw)
    dashboard(pic or (h,None,None),live,'Nikon Z 50   /   USB    %.1f s'%stamp()).save(P/'screen.png')
   emit('view',index=index,live=h,battery=bat,events=movie_events(c) if index%5==0 else [])
   if h['seq'] and h['seq']!=last:
    pkt,ph,w,v=receive(cam,0)
    if ph['seq']!=last:
     last=ph['seq'];pic=ph,w,v
     (P/('play-%06d.pkt'%last)).write_bytes(pkt)
     dashboard(pic,live,'Nikon Z 50   /   USB   /   PLAY').save(P/('play-%06d.png'%last))
     emit('play',status=ph)
     end=min(end,stamp()+12)
  except Busy:
   bad+=1
   if bad>5:break
  index+=1;time.sleep(.16)
 emit('finished',last=last,frames=index)
 if read(cam,10)[0]==0:
  emit('latest',movie=list(movies(cam))[-1])
