"""Reproduce a decoder addressing hypothesis on local data. No camera or MOV writes."""
import av
from analyze_player_xm import D,P,W,H,np,json,hashlib

Q=D/'post-play-095110-880196'
F=Q/'DSC_0068.MOV'
packet=(P/'player.pkt').read_bytes()
luma=np.frombuffer(packet,np.uint8,6144,256).reshape(64,96)
uv=np.frombuffer(packet,np.uint8,3072,6400).reshape(32,48,2)
samples=[luma,uv[:,:,0],uv[:,:,1]]
coords=[np.mgrid[20:H:40,20:W:40]]+[np.mgrid[10:H//2:40,10:W//2:40]]*2
split=[55,28,28]
def stats(d):
    return dict(n=d.size,equal=int((d==0).sum()),mae=float(np.abs(d).mean()),max=int(np.abs(d).max()))
def compare(planes):
    out={}
    for p,ref in enumerate(planes):
        y,x=coords[p]
        d=samples[p].astype('i2')-ref[y,x]
        k=split[p]
        out['YUV'[p]]=dict(before=stats(d[:k]),band=stats(d[k:]))
        if p==0:
            out['Y']['x_lt_512']=stats(d[k:,:13])
            out['Y']['x_ge_512']=stats(d[k:,13:])
    return out
def simulate(which=(),rows=4,full=False):
    # Modify decoded P/I references in the local single-threaded decoder ONLY.
    # No video frames are exported or written back to the input.
    earlier=[]
    with av.open(str(F)) as m:
        s=m.streams.video[0]
        s.codec_context.thread_count=1
        if not full:m.seek(48*s.duration//51,stream=s,backward=True)
        for fr in m.decode(s):
            assert fr.format.name=='yuvj420p' and not fr.is_corrupt
            i=1+round(fr.pts*fr.time_base*25)
            planes=[np.frombuffer(z,np.uint8).reshape(-1,z.line_size)[:z.height,:z.width] for z in fr.planes]
            if full:
                earlier.append(dict(frame=i,kind=av.video.frame.PictureType(fr.pict_type).name,**compare(planes)))
            if i in which:
                n=1<<23
                y,dx=divmod(n//rows,W)
                for j,a in enumerate(planes):
                    factor=1 if j==0 else 2
                    top,extra,x=(y*rows)//factor,rows//factor,dx//factor
                    assert x and extra and top>a.shape[0]//2
                    a[top:,x:]=a[:a.shape[0]-top,:-x]
                    a[top+extra:,:x]=a[:a.shape[0]-top-extra,-x:]
            if i==51:
                return dict(references=list(which),row_group=rows if which else None,**compare(planes)),earlier
    raise ValueError('missing frame 51')
def main():
    sha=hashlib.sha256(F.read_bytes()).hexdigest()
    assert sha==json.loads((D/'decoded-0068.json').read_text())['sha256']
    baseline,allframes=simulate(full=True)
    assert len(allframes)==51 and baseline['Y']['before']['equal']==5278
    variants=[simulate(ref,rows)[0] for ref,rows in [((49,),4),((50,),2),((50,),4),((50,),8),((49,50),4)]]
    for row in [baseline,*variants]:
        print(row['references'],row['row_group'],[(k,round(row[k]['band']['mae'],4),row[k]['band']['equal']) for k in 'YUV'])
    assert variants[2]['Y']['band']['mae']<1
    pre=D/'xm-og30'
    old=json.loads((pre/'journal.json').read_text())
    new=json.loads((Q/'journal.json').read_text())
    state=json.loads((Q/'state.json').read_text())
    pagekeys=['request active tall map','imp ring preview capacity','rec error pending depth','encoded avc1 sensor_word guard','deferred busy1b wait1c wait1d','pool1c pool1d busy2d busy2e','busy1c busy1d capacity1d capacity1b']
    now={key:value for i,keys in enumerate(pagekeys,8) for key,value in zip(keys.split(),state[str(i)],strict=True)}
    ready=[x for x in map(json.loads,(pre/'session-092435.jsonl').read_text().splitlines()) if x['kind']=='ready'][-1]
    changed=[k for k in now if now[k]!=ready[k]]
    summary=dict(after_play=now,changed_from_ready=changed,rec_events_same=old['events']==new['events'],player_calls=new['player_samples'])
    print('post play changes',changed,summary['rec_events_same'])
    result=dict(file_sha256=sha,packet_sha256=hashlib.sha256(packet).hexdigest(),pyav=av.__version__,
       scope='Local H.264 reference perturbation, not Nikon hardware emulation. No output frame modification for measurement. Last two chroma rows in each group are not independently resolved by sparse sampling.',
       state=summary,baseline=baseline,experiments=variants,frames=allframes)
    (Q/'reference.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()

