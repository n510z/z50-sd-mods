"""Replay of 0068 with the four-line reference wrap inferred from PLAY4. No camera IO."""
from pathlib import Path
import json,hashlib,av,numpy as np
D=Path(__file__).resolve().parent
F=next((D.parent/'sd-menu-xm/report').glob('play-*/post-*/DSC_0068.MOV'))
def decode(c):
 s=c.streams.video[0]
 s.codec_context.thread_count=1
 for f in c.decode(s):
  assert not f.is_corrupt and f.width==3840 and f.height==2560
  yield [np.frombuffer(p,np.uint8).reshape(-1,p.line_size)[:p.height,:p.width] for p in f.planes]
def run(w,h,left):
 sha=hashlib.sha256(F.read_bytes()).hexdigest()
 assert sha=='a896fe3bc2daae8ceed811f94132f2c12edf34ab54d58501f03add6ff9128b29'
 observed=(D.parent/'sd-menu-xu/report/monitor0.pkt').read_bytes()
 y=np.frombuffer(observed,np.uint8,6144,256).reshape(64,96).astype(int)
 rows=[]
 with av.open(str(F)) as c, av.open(str(F)) as t:
  for i,(clean,sim) in enumerate(zip(decode(c),decode(t),strict=True),1):
   record={'frame':i}
   for j,(a,b) in enumerate(zip(clean,sim)):
    k=2 if j else 1
    if i==51 and j==0:
     for name,p in [('original',a),('model',b)]:
      d=abs(p[20::40,20::40]-y)
      record[name+'_vs_camera']=[round(d[:h//40].mean(),4),round(d[55:].mean(),4)]
    x=left//k
    d=np.abs(a.astype('i2')-b)
    r=d[:h//k,x:x+w//k]
    big=np.where(d.max(axis=1)>20)[0]
    record['YUV'[j]]=[float(r.mean()),int(r.max()),int(big.min()*k) if len(big) else None,int(np.count_nonzero(r))]
    if i==51 and j==0:record['band_mae']=round(d[2200:].mean(),4)
    t0,offset,extra=2184//k,512//k,4//k
    b[t0:,offset:]=b[:len(b)-t0,:-offset]
    b[t0+extra:,:offset]=b[:len(b)-t0-extra,-offset:]
   rows.append(record)
 assert len(rows)==51
 assert rows[-1]['original_vs_camera'][1]>90 and rows[-1]['model_vs_camera'][1]<1
 assert w==3840 and h==2160 and left==0
 # Compare to measured lower-band contrast (>90). Allow tiny prediction residuals, no repeated stripe.
 assert all(r[p][1]<=4 and r[p][0]<0.00001 and r[p][3]<32 for p in 'YUV' for r in rows),[(r['frame'],p,r[p]) for p in 'YUV' for r in rows if r[p][1]]
 print(rows[-1])
 for p in 'YUV':print(p,max(r[p][0] for r in rows),max(r[p][1] for r in rows),min(r[p][2] for r in rows if r[p][2] is not None))
 (D/'report/model.json').write_text(json.dumps(dict(sha=sha,view=[w,h],left=left,scope='Offline wrap model, camera samples from XT frame 51 only',rows=rows),indent=2))
if __name__=='__main__':run(3840,2160,0)




