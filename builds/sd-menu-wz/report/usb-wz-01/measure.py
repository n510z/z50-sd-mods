from PIL import Image
import numpy as np,json
from pathlib import Path
from fit_sectors import _ycc,predict,HW
from selective import coeff
def measure(a):
  rgb=a.reshape(-1,3).astype(float)
  y,u,v=_ycc(rgb)
  hue=np.arctan2(v,u)*16/np.pi%32
  r,g,b=rgb.T
  return dict(rgb=rgb.mean(axis=0).round(2).tolist(),median=np.median(rgb,axis=0).tolist(),red_pct=round(100*np.mean((r>g+15)&(r>b+15)),2),green_pct=round(100*np.mean((g>r+15)&(g>b+7)),2),hue_bins=np.percentile(hue,[10,50,90]).round(2).tolist(),if_input_model=(255*predict(rgb/255,coeff()).mean(axis=0)).round(2).tolist())
boxes={'body':(260,80,377,220),'top':(256,37,334,59),'edge':(229,245,251,286),'table':(435,277,583,314),'wall':(40,96,160,143)}
report=Path('report/usb-wz-01')
for item in report.glob('*.jpg'):
 a=np.array(Image.open(item))
 stats={k:measure(a[y:Y,x:X]) for k,(x,y,X,Y) in boxes.items()}
 print(item.name,stats)
 (report/(item.stem+'.json')).write_text(json.dumps(dict(regions=boxes,stats=stats),indent=2))
a=np.array(Image.open(report/'mov200.png'))
print('mov23 last frame',measure(a[115:186,301:334]))
