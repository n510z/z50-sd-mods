"""Compare both mode selectors with independent float64 CUBE evaluation."""
from test_mods import lab,row,raw,sha,HERE
from test_cube import render
from looks import LOOKS
from reference import reference, sample
import numpy as np, json
def run():
    out={'sha256':sha(raw),'model':'ARM Unicorn, mocked OS and SD, 16-bit RGB input','look':{}}
    rng=np.random.default_rng(734)
    ramp=np.repeat(np.linspace(0,65535,257,dtype=np.uint16)[:,None],3,axis=1)
    pts=np.concatenate([ramp,rng.integers(65536,size=(1024,3),dtype=np.uint16),sample(32,16,2).reshape(-1,3)])
    results={}
    for mode in (0,1):
        m=lab()
        m.movie=mode
        m.parse()
        for name,title in LOOKS.items():
            assert m.choose(row(m,title))==0
            outpix=render(m,pts)
            if not mode:
                expect=reference(HERE/'looks'/(name+'.cube'),pts)
                diff=abs(outpix.astype(int)-expect.astype(int))
                assert diff.max()<=3,(name,diff.max())
                assert np.all(np.diff(outpix[:257].astype(int),axis=0)>=0)
                results[name]=outpix
                out['look'][name]=dict(points=len(pts),max_error=int(diff.max()),mean_error=float(diff.mean()),neutral_ramp_monotonic=True)
            else:
                assert np.array_equal(outpix,results[name])
                out['look'][name]['same_in_both_modes']=True
            print(mode,name,flush=True)
    assert len({sha(x.tobytes()) for x in results.values()})==len(LOOKS)
    out['passed']=True
    (HERE/'report/looks.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':run()

