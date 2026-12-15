"""XM: one requested real OG30 recording. Keep the same ApplicationMode through FHD, OG and REC."""
from check_play_once import *
sys.path.insert(1,str(D.parent/'sd-menu-xl'))
from inspect_xl import state,movies,handles,storage,read_lut
from s230_record import verdict
def main():
 assert sys.argv[1:]==['--once'] and __debug__
 folder=p/'xm-og30'
 folder.mkdir(exist_ok=True)
 start=time.monotonic()
 def now():return round(time.monotonic()-start,4)
 with (folder/datetime.datetime.now().strftime('session-%H%M%S.jsonl')).open('x') as fp,camera() as cam:
  def emit(kind,**vals):
   print(json.dumps(dict(t=now(),kind=kind,**vals)),file=fp,flush=True)
   if kind!='sample':print(now(),kind,str(vals)[:150],flush=True)
  c=lc.Cam(cam)
  info=cam.device_info()
  assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
  old=state(cam)
  emit('initial',**old,journal=xm.journal(cam),lut=read_lut(cam.send))
  assert old['battery']>30 and storage(cam)[0]['free']>4000000000
  assert old['props']['0xd1a6']==1 and all(old['props'][k]==0 for k in ('0xd1f0','0xd1a2','0xd0a0','0xd0a7'))
  assert old['request']==old['active']==0x3154474f and old['tall']==old['rec']==old['error']==0 and old['guard']!=0x52353247
  before=handles(cam)
  assert not (folder/'REC.once').exists()
  try:
   c.set_prop(0xd1f0,1)
   time.sleep(1.2)
   assert c.prop(0xd1f0)==1 and read(cam,10)[0]==0
   c.set_prop(0xd0a0,7)
   time.sleep(3.7)
   fhd=state(cam);emit('fhd',**fhd)
   assert fhd['props']['0xd0a0']==7 and not fhd['rec'] and not fhd['error'] and fhd['battery']>30
   c.set_prop(0xd0a0,0)
   time.sleep(4)
   for k in range(3):
    d=state(cam)
    emit('ready',**d)
    assert d['battery']>30 and d['props']['0xd0a4']==0 and d['props']['0xd1f0']==1 and d['props']['0xd0a0']==0 and d['props']['0xd1a6']==1
    assert d['rec']==d['error']==0 and 0<max(d['pending'],d['depth'])<10
    assert d['request']==d['active']==0x3154474f and d['tall']==0 and d['sensor_word']&255==5
    assert d['map']==0x33475657 and d['capacity']==0x2e97d000 and d['imp']==0xf236ac00 and d['preview']==0xb987d000 and d['capacity1d']==0x3e1fc00 and not d['deferred']
    assert not any(d[f'busy{i}'] for i in ('1b','1c','1d','2d','2e'))
    time.sleep(.18)
   emit('events_before',events=movie_events(c))
   (folder/'REC.once').touch(exist_ok=False)
   rows=[];reason='65 seconds';b=d['battery']
   try:
    emit('request')
    rc,params=cam.send(0x920a)
    ack=now()
    emit('ack',rc=hex(rc),params=params)
    lastcheck=lastprint=-1
    while now()-ack<65:
     rec,err,q,dep=read(cam,10)
     t0=now()
     avc=read(cam,11)
     elapsed=now()-ack
     if elapsed-lastcheck>=1:
      b=c.prop(0x5001);lastcheck=elapsed
     row=dict(status=dict(rec=rec,error=err),pending=q,depth=dep,avc=avc[:2])
     rows.append([elapsed,row])
     emit('sample',t0=t0,battery=b,**row)
     if elapsed-lastprint>=3:
      print('recording',elapsed,rec,q,dep,avc[0],b,flush=True);lastprint=elapsed
     flag=verdict(rows)
     if max(q,dep)>=11:flag='queue limit'
     if b is None or b<=30:flag='battery limit'
     if rc!=0x2001 and elapsed>.6:flag='unconfirmed start'
     if rec==0 and any(v[1]['status']['rec']==1 for v in rows):flag='closed'
     if flag:reason=flag;break
     time.sleep(.09 if elapsed<4 else .22)
   finally:
    rec,err,q,dep=read(cam,10)
    emit('decision',reason=reason,rec=rec,error=err,q=q,depth=dep)
    if rec==1:
     code,params=cam.send(0x920b)
     emit('stop',rc=hex(code),params=params)
    for i in range(60):
     time.sleep(.15)
     rec,err,q,dep=read(cam,10)
     if rec==0 and i>=6:break
    if not rec:
     j=xm.journal(cam)
     (folder/'journal.json').write_text(json.dumps(j,indent=2,ensure_ascii=False),encoding='utf8')
     emit('results',journal=j,events=movie_events(c))
  finally:
   if read(cam,10)[0]==0:
    if c.prop(0xd0a0)==7:
     c.set_prop(0xd0a0,0);time.sleep(3.5)
    if c.prop(0xd1f0)==1:
     c.set_prop(0xd1f0,0);time.sleep(.7)
    emit('restored',app=c.prop(0xd1f0),size=c.prop(0xd0a0),battery=c.prop(0x5001),rec=read(cam,10)[0])
  added=handles(cam)-before
  emit('added',handles=sorted(added))
  if added:
   latest=list(movies(cam))[-1];emit('latest',**latest)
   (folder/'latest.json').write_text(json.dumps(latest,indent=2))
if __name__=='__main__':main()
