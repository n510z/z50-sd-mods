"""Single authorized XL capture. No auto-retry, no size changes, no device flash writes."""
from inspect_xl import *
from s230_record import verdict
from argparse import ArgumentParser
def main():
 ap=ArgumentParser()
 ap.add_argument('--once',action='store_true',required=True)
 ap.parse_args()
 folder=D/'report'/'og30-xl-one'
 folder.mkdir(exist_ok=False)
 print(folder,flush=True)
 start=time.monotonic()
 def now():return round(time.monotonic()-start,5)
 with (folder/'capture.jsonl').open('x',encoding='utf8') as fp,camera() as cam:
  def log(kind,**kwargs):
   d=dict(t=now(),kind=kind,**kwargs)
   fp.write(json.dumps(d)+'\n');fp.flush()
   if kind=='sample':print(d['t'],d['rec'],d['error'],d['pending'],d['depth'],d['encoded'],d['avc1'],d.get('map',''),flush=True)
   else:print(d['t'],kind,str(kwargs)[:280],flush=True)
  c=lc.Cam(cam)
  def poll(group,i):
   row={'group':group}
   for k in ([10,11,8,9,12,13,14] if i%3==0 else [10,11]):
    row.update(zip(labels[k],read(cam,k)))
    row['t'+str(k)]=now()
   if i%3==0:row['prohibit']=c.prop(0xd0a4,4);row['events']=movie_events(c)
   log('sample',**row)
   return row
  assert cam.device_info()['model'].strip()=='Z 50'
  d=state(cam)
  log('initial',**d,events=movie_events(c),lut=read_lut(cam.send))
  assert d['battery']>=40 and storage(cam)[0]['free']>4000000000
  assert d['props']['0xd1a6']==1 and all(d['props'][k]==0 for k in ('0xd1f0','0xd1a2','0xd0a0','0xd0a7'))
  assert d['active']==d['request']==0x3154474f and d['tall']==d['rec']==d['error']==0 and d['guard']!=0x52353247
  before=handles(cam)
  try:
   c.set_prop(0xd1f0,1)
   time.sleep(.85)
   pre=state(cam)
   log('ready',**pre,events=movie_events(c))
   assert pre['battery']>=40 and pre['props']['0xd0a4']==0 and pre['props']['0xd1f0']==1 and not pre['rec'] and not pre['error'] and pre['pending']<10 and pre['depth']<10
   assert pre['request']==pre['active']==0x3154474f and pre['props']['0xd0a0']==0
   assert pre['map']==0x33475657 and pre['capacity']==0x2e97d000 and pre['imp']==0xf236ac00 and pre['preview']==0xb987d000 and pre['capacity1d']==0x3e1fc00 and not pre['deferred']
   rows=[]; reason='five seconds'; i=0
   log('request')
   try:
    code,params=cam.send(0x920a)
    ack=now()
    log('ack',code=hex(code),params=list(params),param_count=len(params))
    while now()-ack<5:
     row=poll('rec',i)
     rows.append([now()-ack,dict(status=dict(rec=row['rec'],error=row['error']),pending=row['pending'],depth=row['depth'],avc=[row['encoded'],row['avc1']])])
     flag=verdict(rows)
     if row['rec']==0 and i>0 and any(v[1]['status']['rec']==1 for v in rows):flag='recorder already idle'
     if max(row['depth'],row['pending'])>=11:flag='queue limit'
     if code!=0x2001 and now()-ack>0.6:flag='ambiguous REC response'
     if flag:reason=flag;break
     i+=1
     time.sleep(.045)
   finally:
    rec,error,pend,depth=read(cam,10)
    log('decision',reason=reason,rec=rec,error=error,pending=pend,depth=depth)
    if rec==1:
     log('send_stop')
     stop,params=cam.send(0x920b)
     log('stop_ack',code=hex(stop),params=list(params),param_count=len(params))
    else:log('stop_not_sent',rec=rec)
    for i in range(45):
     row=poll('after',i)
     if row['rec']==0 and i>=10:break
     time.sleep(.13)
  finally:
   if read(cam,10)[0]==0 and c.prop(0xd1f0)==1:
    c.set_prop(0xd1f0,0)
    time.sleep(.5)
   log('restored',**state(cam),events=movie_events(c))
  new=handles(cam)-before
  log('added',handles=sorted(new))
  if new:
   latest=list(movies(cam))[-1]
   log('latest',**latest)
if __name__=='__main__':main()
