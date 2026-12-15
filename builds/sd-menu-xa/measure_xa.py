from pathlib import Path
import json,sys
from PIL import Image
import numpy as np
sys.path.insert(0,str(Path('../sd-menu-wz').resolve()))
from selective import coeff
from fit_sectors import _ycc,predict
def compare(box):
    rgb=box.reshape(-1,3).astype(float)
    y,u,v=_ycc(rgb)
    return dict(rgb=rgb.mean(axis=0).round(1).tolist(),hue=np.percentile(np.arctan2(v,u)*16/np.pi%32,[10,50,90]).round(1).tolist(),model_as_input=(255*predict(rgb/255,coeff()).mean(axis=0)).round(1).tolist())
for folder in Path('report').glob('physical-*'):
    box={'first':(211,105,271,206),'manual':(211,105,271,206),'ir':(92,98,137,230),'off':(78,98,123,230),'off2':(78,98,123,230)}.get(folder.name.split('-')[-1])
    if box is None:continue
    x,y,X,Y=box
    summary={}
    for path in sorted(folder.glob('lv*.jpg')):
        rgb=np.array(Image.open(path))
        summary[path.name]=compare(rgb[y:Y,x:X])
    print(folder,summary)
    (folder/'region.json').write_text(json.dumps({'box':list(box),'observations':summary},indent=2))
