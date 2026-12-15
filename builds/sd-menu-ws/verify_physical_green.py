"""Compare only the two consented WS clips. No USB control or file modification on SD."""
from pathlib import Path
import numpy as np
import json,os,hashlib,av
from PIL import Image
from fit_sectors import predict,fit
HERE=Path(__file__).resolve().parent
folder=Path(os.environ['TEMP'])/'Z50-WS-1215-pair'
out={}
def decode(name,tag):
    p=folder/name
    log=json.loads((HERE/'report'/('ws-pair-'+tag+'.json')).read_text())
    assert log['clips'][0][1:]==[name,p.stat().st_size]
    with av.open(str(p)) as v:
        stream=v.streams.video[0]
        stream.thread_type='AUTO'
        frames=[]; times=[]
        for frame in v.decode(stream):
            times.append(frame.time)
            frames.append(frame.reformat(width=320,height=180,format='rgb24').to_ndarray())
        d=np.array(frames)
        stats={'file':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size':[stream.width,stream.height],
               'rate':str(stream.average_rate),'frames':len(d),'codec':stream.codec_context.name,
               'duration':float(stream.duration*stream.time_base),'max_step':max(np.diff(times)),
               'median_mean':np.round(np.mean(d[len(d)//2],axis=(0,1)),2).tolist(),
               'temporal_mae':float(np.mean(np.abs(np.diff(d[3:].astype(float),axis=0))))}
        out[tag]=stats
        print(stats,flush=True)
        return np.median(d[len(d)//4:3*len(d)//4],axis=0)
ir=decode('DSC_0010.MOV','green-infrared')
off=decode('DSC_0009.MOV','green-off')
pred=predict(off.reshape(-1,3)/255,fit(HERE/'card/IRVIBES.Z3D')).reshape(off.shape)*255
mask=(off[:,:,1]-off[:,:,0]>18)&(off[:,:,1]-off[:,:,2]>12)&(off[:,:,1]>45)
interesting=np.max(abs(pred-off),axis=2)>25
out['regions']={}
for label,m in [('all',np.ones_like(mask)),('green',mask),('predicted_delta_gt25',interesting),('left',np.indices(mask.shape)[1]<160),('right',np.indices(mask.shape)[1]>=160)]:
    a,b,c=off[m],ir[m],pred[m]
    if not len(a): continue
    region={'count':len(a),'mean_rgb_off_on_model':[np.round(k.mean(axis=0),1).tolist() for k in (a,b,c)],'mae_off_on':float(abs(a-b).mean()),'mae_off_model':float(abs(a-c).mean()),'mae_on_model':float(abs(b-c).mean())}
    out['regions'][label]=region
    print(label,region)
(HERE/'report/physical-ws-green.json').write_text(json.dumps(out,indent=2))
Image.fromarray(np.concatenate((off,ir,pred),axis=1).clip(0,255).astype('uint8')).save(folder/'green-off-on-model.png')
