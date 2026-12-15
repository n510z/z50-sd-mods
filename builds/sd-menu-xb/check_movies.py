"""PC decode and cross-check of XB slot sizes against real camera files."""
from build_xb import *
import av,sys
out=HERE/'report/movies.json'
log={}
for path in ([Path(a) for a in sys.argv[1:]] or [ROOT/'emulator/reports/s197-evidence/second/w2/video/DSC_0312.MOV']):
 with av.open(str(path)) as src:
    v=src.streams.video[0]
    meta=json.loads((HERE/'report/arm.json').read_text())
    assert meta['sha256']==sha(FW.read_bytes())
    rec=next(row['xb'] for row in meta['results'] if row['xb']['size']==[v.width,v.height])
    v.thread_type='AUTO'
    n=0
    for f in src.decode(v):
        assert not f.is_corrupt and (f.width,f.height)==(v.width,v.height)
        assert f.format.name in ['yuv420p','yuvj420p']
        assert rec['codec_uv']==rec['screen_uv']>=f.width*f.height
        assert rec['step']>=rec['codec_uv']+f.width*f.height//2
        n+=1
    assert n==v.frames and n
    log[path.name]=dict(size=rec['size'],frames=n,rate=str(v.average_rate),avc_level=v.codec_context.extradata[3],sha256=sha(path.read_bytes()),xb=meta['sha256'],test='PyAV PC decode, checked against ARM slot calculations')
    print(log[path.name],flush=True)
out.write_text(json.dumps(log,indent=2))
