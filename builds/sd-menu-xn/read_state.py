from check_xn import *
from log_xl import camera,lc,read,labels
import xm,datetime,monitor
q=ROOT/'report'/datetime.datetime.now().strftime('after-%Y%m%d-%H%M%S')
q.mkdir()
print(q,flush=True)
st={}
def save():
 (q/'state.json').write_text(json.dumps(st,indent=2))
with camera() as cam:
 c=lc.Cam(cam);i=cam.device_info()
 st['model']=i['model'];st['version']=i['version'];st['charge']=c.prop(0x5001)
 print(st,flush=True);save()
 if i['model'].strip()!='Z 50' or i['version']!='V2.60' or (st['charge'] or 0)<30:raise SystemExit()
 for x in [0xd1a6,0xd1f0,0xd0a0,0xd0a4,0xd0a7]:st[hex(x)]=c.prop(x)
 save()
 print(st,flush=True)
 st['page0']=read(cam,0);save()
 if st['0xd1a6']!=1:raise SystemExit()
 for k in [10,8,9,11,12,13,14]:
  vals=read(cam,k)
  st.update(dict(zip(labels[k],vals)));save()
  if k==10 and vals[0]:raise SystemExit()
 print({k:hex(v) for k,v in st.items() if isinstance(v,int)},flush=True)
 try:
  j=xm.journal(cam)
  (q/'journal.json').write_text(json.dumps(j,indent=2))
  print('events',j['total'],'calls',j['player_samples'],flush=True)
  if j['player_samples']:
   raw,h,a,b=monitor.receive(cam,0)
   (q/'player.pkt').write_bytes(raw)
   print(h['seq'],h['flags'],raw[160:168].hex())
   monitor.dashboard((h,a,b),caption='Nikon Z 50 / PLAY 4').save(q/'compare.png')
 except Exception as e:
  st['debug_error']=repr(e);save();print(repr(e))
