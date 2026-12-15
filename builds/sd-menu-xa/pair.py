from pathlib import Path
from PIL import Image
import json,numpy as np
regions={'body':(92,98,137,230),'shoulder':(58,35,128,67),'top':(65,5,130,13),'table':(229,273,383,312),'wall':(207,121,291,150),'white':(586,42,623,145)}
def crops(key):
    folder=next(Path('report').glob('physical-*-'+key))
    dx=0 if key=='ir' else -14
    rgb=np.stack([np.asarray(Image.open(folder/f'lv{i}.jpg')) for i in range(3)]).astype(float)
    return {k:rgb[:,y:Y,x+dx:X+dx].reshape(-1,3) for k,(x,y,X,Y) in regions.items()}
def observe(rgb):
    r,g,b=rgb.T
    y=.2126*r+.7152*g+.0722*b
    u=(b-y)/1.8556
    v=(r-y)/1.5748
    return {'rgb':rgb.mean(axis=0).round(2).tolist(),'hue':np.percentile(np.arctan2(v,u)*16/np.pi%32,[10,50,90]).round(1).tolist(),'red_percent':float(np.round(100*((r>g+15)&(r>b+15)).mean(),2)),'green_percent':float(np.round(100*((g>r+15)&(g>b+7)).mean(),2))}
if __name__=='__main__':
    out={key:{k:observe(rgb) for k,rgb in crops(key).items()} for key in ('off2','ir')}
    for k in regions:print(k,out['off2'][k],out['ir'][k])
    Path('report/pair.json').write_text(json.dumps({'ir_boxes':regions,'off_x_shift':-14,'images_each':3,'estimates':out},indent=2))
