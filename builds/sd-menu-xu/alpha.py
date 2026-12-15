import sys, json, time, datetime
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from log_xl import camera,lc,read
import xm
rows=[]
with camera() as cam:
 c=lc.Cam(cam)
 assert cam.device_info()['model'].strip()=='Z 50' and c.prop(0x5001)>=30 and c.prop(0xd1a6)==1
 t=time.monotonic()
 for i in range(80):
  assert read(cam,10)[0]==0
  h,b=xm.request(cam,6,2)
  a=np.frombuffer(b,np.uint8,17280,128).reshape(24,720)[6:,16:162]
  rows.append([round(time.monotonic()-t,4),int((a==226).sum()),int((a!=0).sum()),int(a.size)])
print(rows[:10],sorted(set(tuple(row[1:]) for row in rows))[:15])
(D/'report'/datetime.datetime.now().strftime('alpha-%Y%m%d-%H%M%S.json')).write_text(json.dumps(rows))
