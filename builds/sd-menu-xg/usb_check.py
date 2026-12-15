from pathlib import Path
import datetime,sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'s174-tools'))
from s208_wi import camera,lc,storage
dest=D/'report'/datetime.datetime.now().strftime('usb-check-%Y%m%d-%H%M%S.json')
with camera() as cam:
 i=cam.device_info()
 c=lc.Cam(cam)
 assert i['model'].strip()=='Z 50'
 ops=i['operations']
 d=dict(model=i['model'],version=i['version'],battery=c.prop(0x5001),storage=storage(cam),operations=list(map(hex,ops)),send_info=0x100c in ops,send_object=0x100d in ops,send_object_prop_list=0x9808 in ops,writes=0)
 dest.write_text(json.dumps(d,indent=2))
 print(dest,d,flush=True)
