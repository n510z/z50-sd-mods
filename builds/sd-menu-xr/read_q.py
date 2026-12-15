"""Read only XQ's fixed status page and recording state. Does not start playback or REC."""
import sys,datetime,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from log_xl import camera,lc,read,labels
with camera() as cam:
 c=lc.Cam(cam);info=cam.device_info()
 if info['model'].strip()!='Z 50' or info['version']!='V2.60':raise RuntimeError('Wrong camera')
 status={'battery':c.prop(0x5001)}
 if (status['battery'] or 0)<30 or c.prop(0xd1a6)!=1:raise RuntimeError('Check battery and movie switch')
 for page in (10,8,9,11,12,13,14):
  status.update(dict(zip(labels[page],read(cam,page))))
  if status['rec']:raise RuntimeError('Recording')
 status.update(dict(zip(['player_open_calls','player_result','file_open_ok','og30_worker'],read(cam,15))))
 status['reason']={0:'not routed',1:'heap',2:'original header',3:'original geometry',4:'copy header',5:'mismatch',6:'copy opened',7:'copy open failed; tried original'}.get(status['player_result'],'unknown')
 print(status)
 (D/'report'/datetime.datetime.now().strftime('usb-%Y%m%d-%H%M%S.json')).write_text(json.dumps(status,indent=2))
