"""Offline replay of one saved XM player packet. No camera libraries or USB."""
import json
import hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from monitor import decode

D=Path(__file__).resolve().parent/'report'/'play-20261216-091727'
P=D/'player-ram-094613-485676'
W,H=3840,2560
N=1<<23

def metric(x):
    return round(float(np.mean(np.abs(x))),3)

def match(a,ref):
    h,w=a.shape
    delta=np.abs(np.diff(a,axis=0)).mean(axis=1)
    # Search for the largest transition in the bottom fifth, independent of model.
    k=int(delta[4*h//5-1:].argmax()+4*h//5)
    scores=[(metric(a[k:]-np.roll(a[:h-k],i,axis=1)),i) for i in range(-w//2,w//2)]
    error,shift=min(scores)
    yy,xx=np.mgrid[k:h,:w]
    x=((xx+.5)*W/w).astype(int)
    y=((yy+.5)*H/h).astype(int)
    def pc(u,v):
        return ref[(v*480//H).clip(0,479),(u*720//W).clip(0,719)]
    def block(r):
        # Hypothetical wrap after N luma pixels in groups of r rows.
        # Fit to image geometry only, not evidence of a physical address alias.
        sy,dx=divmod(N//r,W)
        top=y-r*sy-r*(x<dx)
        return dict(rows_per_group=r,y=r*sy,dx=dx,mae=metric(a[k:]-pc((x-dx)%W,top)))
    return dict(grid=[w,h],first_repeated_row=k,previous_sample_y=(k-.5)*H/h,
        next_sample_y=(k+.5)*H/h,transition_mae=round(float(delta[k-1]),3),
        top_shift_samples=shift,dx_in_source=round(shift*W/w,2),top_shift_mae=error,
        top_no_shift_mae=scores[w//2][0],pc_true_bottom_mae=metric(a[k:]-pc(x,y)),
        models=[block(r) for r in (1,2,4,8,16,32)])

def main():
    data=(P/'player.pkt').read_bytes()
    st,_,_=decode(data,0)
    assert st['sha256']==json.loads((P/'header.json').read_text())['sha256']
    assert st['flags']==7 and st['size']==[W,H]
    y,uv,w,h=st['source']
    base,n,slot0,step,slot10,index=st['pool']
    assert (w,h)==(W,H) and uv-y==w*h and step==w*h*3//2
    assert y==base+index*step and base==slot0 and 0<=index<10 and n>=10*step and not slot10
    assert st['lcd'][2]==720+(480<<16) and st['lcd'][6:]==[720,720]
    result=dict(packet_sha256=hashlib.sha256(data).hexdigest(),sequence=st['seq'],
       uv_offset=hex(uv-y),slot_step=hex(step),slot=index,frame_size=[w,h],
       caution='No filename or PTS in XM packet. PC captures are scene references only. Approximate luma from RGB. Y sampling steps are 40 and 42.67 source pixels. No hardware register or causal inference from model fit.')
    for name,offset,w,h in [('input',256,96,64),('panel',9472,90,60)]:
        a=np.frombuffer(data,np.uint8,w*h,offset).reshape(h,w).astype(float)
        result[name]={}
        for i in (1,25,51):
            with Image.open(D/f'0068-{i}.png') as im:
                ref=np.array(im.convert('L'),dtype=float)*219/255+16
            result[name][str(i)]=v=match(a,ref)
            print(name,i,v['first_repeated_row'],v['dx_in_source'],v['top_shift_mae'],v['top_no_shift_mae'],v['pc_true_bottom_mae'],[m['mae'] for m in v['models']])
    (P/'stripe.json').write_text(json.dumps(result,indent=2),encoding='utf8')

if __name__=='__main__':main()
