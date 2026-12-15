"""Exercise SD R16 I/O in both modes, then a separate host codec round trip."""
from test_mods import lab,apply,raw,sha,HERE
from reference import sample,stream,pixels,reference,encode
from looks import LOOKS
import json, numpy as np

def run():
    out=HERE/'report'/'looks'
    out.mkdir(exist_ok=True)
    result=dict(sha256=sha(raw),model='Unicorn ARM, simulated SD and OS. H.264 round trip on host with PyAV.',runs=[])
    for movie in (0,1):
        data=sample(96,54,3 if movie else 1)
        for name,title in LOOKS.items():
            m=lab()
            m.movie=movie
            assert m.parse()>1
            m.files['A:\\INPUT.R16']=stream(data)
            apply(m,title)
            apply(m,'RENDER INPUT.R16')
            blob=m.written['A:\\RESULT.R16']
            actual=pixels(blob)
            ref=reference(HERE/'looks'/(name+'.cube'),data)
            err=np.abs(actual.astype(int)-ref.astype(int))
            assert actual.shape==data.shape and err.max()<=3 and np.any(actual!=data)
            mode='video' if movie else 'photo'
            (out/(name+'-'+mode+'.R16')).write_bytes(blob)
            rec=dict(mode=mode,look=name,shape=data.shape,max_error=int(err.max()),mean_error=float(err.mean()),sha256=sha(blob))
            if movie:
                photo=pixels((out/(name+'-photo.R16')).read_bytes())
                assert np.array_equal(photo[0],actual[0])
                rec['first_matches_photo']=True
                rec['host_h264_rgb_mae']=float(encode(actual,out/(name+'.mp4')))
                assert rec['host_h264_rgb_mae']<12,rec
            result['runs'].append(rec)
            print(rec,flush=True)
    result['passed']=True
    (out/'tests.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()

