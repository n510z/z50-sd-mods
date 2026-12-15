"""Check the LCD sampling extent against decoded pixels. This is not a simulation of hardware filtering."""
from build_xd import *
import numpy as np
import av
def main(folder):
 log=json.loads((HERE/'report/play.json').read_text())
 movies=json.loads((HERE/'report/movies.json').read_text())
 assert log['sha256']==sha(FW.read_bytes())
 results={}
 for name,item in log['headers'].items():
    f=folder/name
    assert sha(f.read_bytes())==movies[name]['sha256']
    w,h=movies[name]['size']
    width,rows,pitch,offset,sx,sy=item['scaler']
    dw,dh=item['decoder']['lcd'][:2]
    assert w==width and pitch*rows==w*h and offset>=w*h
    yy=(np.arange(dh)*sy>>16)*(pitch//w)
    xx=(np.arange(dw)*sx>>16)
    assert yy[-1]>=h-8 and xx[-1]>=w-8
    count=0
    with av.open(str(f)) as c:
        c.streams.video[0].codec_context.thread_type='AUTO'
        for frame in c.decode(video=0):
            assert not frame.is_corrupt
            plane=frame.planes[0]
            a=np.frombuffer(plane,np.uint8).reshape(-1,plane.line_size)[:h,:w].copy()
            dma=a.reshape(-1)[np.arange(dh)[:,None]*sy//65536*pitch+xx]
            assert np.array_equal(dma,a[yy[:,None],xx])
            count+=1
    assert count==movies[name]['frames']
    results[name]=dict(frames=count,last_row=int(yy[-1]),last_pixel=int(xx[-1]),source_height=h)
    print(name,results[name],flush=True)
 (HERE/'report/sampling.json').write_text(json.dumps(dict(sha256=log['sha256'],passed=True,nearest_sample_only=True,results=results),indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
