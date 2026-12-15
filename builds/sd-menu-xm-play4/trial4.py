"""Offline analysis of the physical PLAY 4 trial. No camera or file writes except a JSON report."""
from read4 import D,MOV,X,Y,refs,compare,extract,monitor,hashlib,json,av,np
Q=D/'report/check-20261216-101900-741220'
PREV=D.parent/'sd-menu-xm/report/play-20261216-091727/player-ram-094613-485676'
def score(d):
    return {'n':d.size,'mae':float(abs(d).mean()),'exact':int((d==0).sum()),'peak':int(abs(d).max())}
def evaluate(rows,records,samples,luma):
    result={}
    with av.open(str(MOV)) as src:
        s=src.streams.video[0]
        s.codec_context.thread_count=1
        for frame in src.decode(s):
            i=1+round(frame.pts*frame.time_base*25)
            assert not frame.is_corrupt and frame.format.name=='yuvj420p'
            pl=frame.planes[0]
            a=np.frombuffer(pl,np.uint8).reshape(-1,pl.line_size)[:2560,:3840]
            if i in records:
                d=samples[i]-a[Y,X]
                result[i]=dict(upper=score(d[:10]),band=score(d[10:]))
            if i==51:
                d=luma-a[20::40,20::40]
                result[i]=dict(upper=score(d[:55]),band=score(d[55:]))
            if rows:
                # Change the previous reference in PC decoder memory, only
                # AFTER measuring it. The source and Nikon packet remain intact.
                y,x=divmod((1<<23)//rows,3840)
                y*=rows
                a[y:,x:]=a[:2560-y,:3840-x]
                a[y+rows:,:x]=a[:2560-y-rows,3840-x:]
    return result
def main():
    packet=(Q/'player.pkt').read_bytes()
    old=(PREV/'player.pkt').read_bytes()
    st=monitor.decode(packet,0)[0]
    assert st['seq']==260 and st['flags']==7
    assert st['sha256']==json.loads((Q/'header.json').read_text())['sha256']
    r=compare(packet,refs(MOV))
    assert [v['frame'] for v in r]==[1,3,7,11]
    samples={v['frame']:p[2] for v,p in zip(r,extract(packet),strict=True)}
    luma=np.frombuffer(packet,np.uint8,6144,256).reshape(64,96).astype(int)
    result={'physical':True,'seq':st['seq'],'sha256':st['sha256'],'mov_sha256':hashlib.sha256(MOV.read_bytes()).hexdigest(),
            'av':av.__version__,'points':list(zip(X.tolist(),Y.tolist())),'measurements':r,
            'addresses':[hex(monitor.decode(b,0)[0]['source'][0]) for b in (old,packet)],
            'same_as_previous_input':packet[256:9472]==old[256:9472],
            'same_as_previous_panel':packet[9472:17572]==old[9472:17572],
            'scope':'First four signatures and last full thumbnail. 260 calls are not 260 saved frames. Reference perturbations are offline simulations, not observed Nikon registers.',
            'models':{}}
    print(result['addresses'],result['same_as_previous_input'],result['same_as_previous_panel'],flush=True)
    for rows in [0,2,4,8]:
        t=evaluate(rows,samples,samples,luma)
        print(rows,[(i,round(s['band']['mae'],3),s['band']['exact'],s['band']['peak']) for i,s in t.items()],flush=True)
        result['models'][rows]=t
    (Q/'reference-trial.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
