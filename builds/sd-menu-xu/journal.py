from pathlib import Path
import sys,json,datetime
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from log_xl import camera,lc,read
import xm,monitor
with camera() as cam:
 c=lc.Cam(cam)
 info=cam.device_info()
 assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
 assert c.prop(0x5001)>=30 and c.prop(0xd1a6)==1 and read(cam,10)[0]==0
 out={'status':{k:read(cam,k) for k in range(8,16)}}
 try: out['journal']=xm.journal(cam)
 except RuntimeError as e: out['journal_error']=str(e)
 for k in (0,1):
  try:
   data,st,*_=monitor.receive(cam,k)
   out['header'+str(k)]=st
   (D/'report'/('monitor%d.pkt'%k)).write_bytes(data)
  except (monitor.Busy,RuntimeError) as e: out['monitor_error'+str(k)]=str(e)
 print(str(out)[:1500])
 (D/'report'/datetime.datetime.now().strftime('journal-%Y%m%d-%H%M%S.json')).write_text(json.dumps(out,indent=1))
