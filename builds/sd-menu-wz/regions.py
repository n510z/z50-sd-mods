"""Read-only comparison of existing LV JPEGs and MOV frame. No USB, no image editing."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
base=Path(__file__).resolve().parent
wy=base.parent/'sd-menu-wy'
sys.path.insert(0,str(wy))
from fit_sectors import predict,samples
report=base/'report'
d=(wy/'kit/IRVIBES.D4P').read_bytes()
hs=np.frombuffer(d[416:800],'<i2').reshape(6,32)
frames={n:np.asarray(Image.open(report/n).convert('RGB')) for n in ('before-rec.jpg','during-rec.jpg','after-rec.jpg','mov22.png')}
assert all(x.shape==(360,640,3) for x in frames.values())
regions={'bottle_body':[170,175,260,230],'bottle_top':[150,18,290,62],'table_left':[60,270,116,286],'wall_left':[42,132,98,160],'wall_rear':[350,126,421,159],'cupboard':[578,27,630,94],'light_spot':[405,206,446,224],'wood':[365,48,425,80]}
result={'comments':'640x360, x1 y1 x2 y2, right/bottom exclusive. Mean RGB code values. Uncalibrated. Camera and subjects may move. Host predictions on patch means, not linear scene data.','regions':{},'IR_WY_D4P_SHA256':hashlib.sha256(d).hexdigest()}
for key,(x,y,X,Y) in regions.items():
    obs={k:a[y:Y,x:X].mean((0,1)) for k,a in frames.items()}
    t=obs['before-rec.jpg'][None,:]/255.
    vals={n:np.round(v,1).tolist() for n,v in obs.items()}
    vals['predicted_D4P']=np.round(predict(t,hs)[0]*255,1).tolist()
    vals['predicted_Z3D']=np.round(samples(wy/'kit/IRVIBES.Z3D',t)[1][0]*255,1).tolist()
    vals['box']=regions[key]
    result['regions'][key]=vals
    print(key,*vals.values())
(report/'regions.json').write_text(json.dumps(result,indent=2))
