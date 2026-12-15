"""Offline by default. --camera reads one saved XM packet, never starts PLAY or REC."""
from pathlib import Path
import argparse,struct,sys,hashlib,json,datetime
import av,numpy as np
D=Path(__file__).resolve().parent
XM=D.parent/'sd-menu-xm'
sys.path.insert(0,str(XM))
import monitor
MOV=XM/'report/play-20261216-091727/post-play-095110-880196/DSC_0068.MOV'
POS=np.array([3196,2943,2604,1617,3565,2113,998,1706,563,3963,
 55*96+35,56*96+58,57*96+45,58*96+66,59*96+57,60*96+30,61*96+6,
 62*96+9,63*96+53,63*96+74])
Y=POS//96*40+20
X=POS%96*40+20
def extract(raw):
    h,_,_=monitor.decode(raw,0)
    tag,count=struct.unpack_from('<II',raw,160)
    if tag!=0x31503458 or not 1<=count<=4:raise ValueError('No PLAY 4 signatures in XM packet')
    if h['size']!=[3840,2560]:raise ValueError('Unexpected dimensions')
    prev=0
    for k in range(count):
        seq,slot,*values=struct.unpack_from('<22B',raw,168+k*22)
        if not prev<seq<=h['seq'] or (seq!=1 and seq%4) or slot>=10:raise ValueError('Bad signature')
        yield seq,slot,np.array(values,dtype=int)
        prev=seq
def refs(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!='a896fe3bc2daae8ceed811f94132f2c12edf34ab54d58501f03add6ff9128b29':
        raise ValueError('Expected reference DSC_0068.MOV')
    clean=[];wrap=[];kinds=[]
    with av.open(str(path)) as m:
        for fr in m.decode(video=0):
            if fr.is_corrupt or (fr.width,fr.height)!=(3840,2560):raise ValueError('Invalid reference')
            p=fr.planes[0]
            a=np.frombuffer(p,np.uint8).reshape(-1,p.line_size)
            clean.append(a[Y,X])
            wrap.append(a[Y[10:]-2184-4*(X[10:]<512),(X[10:]-512)%3840])
            kinds.append(av.video.frame.PictureType(fr.pict_type).name)
    if len(clean)!=51:raise ValueError('Incomplete clip')
    return np.array(clean,int),np.array(wrap,int),kinds
def compare(raw,reference):
    clean,wrap,kinds=reference
    output=[]
    for seq,slot,val in extract(raw):
        dist=np.abs(clean[:,:10]-val[:10]).sum(1)
        i,j=dist.argsort()[:2]
        exact=bool(dist[i]==0 and dist[j]>0)
        low=val[10:]
        normal=float(np.abs(low-clean[i,10:]).mean())
        repeated=float(np.abs(low-wrap[i]).mean())
        status='uncertain'
        if exact and normal<=3 and repeated>40:status='clean'
        if exact and repeated<=12 and normal>40:status='repeat'
        output.append(dict(call=seq,slot=slot,frame=int(i+1) if exact else None,kind=kinds[i] if exact else None,
            top_sum=int(dist[i]),runner_up=int(dist[j]),normal_mae=normal,repeat_mae=repeated,result=status))
    return output
def grab():
    from log_xl import camera,lc,read
    with camera() as cam:
        info=cam.device_info()
        if info['model'].strip()!='Z 50' or info['version']!='V2.60':raise RuntimeError('Need Z 50 C2.60')
        c=lc.Cam(cam)
        if (c.prop(0x5001) or 0)<30 or c.prop(0xd1a6)!=1 or read(cam,10)[0]:raise RuntimeError('Need battery >=30%, idle movie mode')
        data=monitor.receive(cam,0)[0]
    p=D/'report'/datetime.datetime.now().strftime('camera-%Y%m%d-%H%M%S-%f.pkt')
    p.write_bytes(data)
    print(p)
    return p
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    source=ap.add_mutually_exclusive_group(required=True)
    source.add_argument('--camera',action='store_true')
    source.add_argument('--packet',type=Path)
    a=ap.parse_args()
    path=grab() if a.camera else a.packet
    result=compare(path.read_bytes(),refs(MOV))
    text=json.dumps(result,indent=2)
    print(text)
    if a.camera:path.with_suffix('.json').write_text(text)
