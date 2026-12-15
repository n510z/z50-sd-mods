"""Restore the supplied QEMU tone response in a normalized RGB pipeline."""
import json
import numpy as np
from build import OUT,CARD,EG,HERE,sha
from log_reference import log_reference
from reference import reference

def develop(stem):
    curve=(CARD/(stem+'.NKC')).read_bytes()[16:426]
    src,blob=log_reference(stem,dict(profile=stem,curve_sha256=sha(curve)))
    nodes=np.frombuffer(blob[32:-4],'<i4')[:99:3]/65535
    assert np.all(np.diff(nodes)>0)
    x=np.linspace(0.,1.,33)
    inv=np.interp(x,nodes,x)
    b,g,r=np.indices((33,33,33))
    rgb=inv[np.stack((r,g,b),-1)].reshape(-1,3)
    path=OUT/(stem+'-to-Stock.cube')
    np.savetxt(path,rgb,header='TITLE "Z50 SD MOD '+stem+' to Stock RGB"\nLUT_3D_SIZE 33',
               comments='',fmt='%.9f')
    # Validate the exported file, including its axis order, without video compression.
    v=np.arange(65536)
    p=np.stack((v,v[::-1],(v*3571)%65536),-1)
    error=abs(reference(path,reference(src,p)).astype(int)-p)/257
    result=dict(name=path.name,sha256=sha(path.read_bytes()),curve=sha(curve),levels=len(p),
                max_error_8bit=float(error.max()),mean_error_8bit=float(error.mean()))
    print(result)
    assert result['max_error_8bit']<2 and result['mean_error_8bit']<.4
    return result

if __name__=='__main__':
    report=dict(sha256=sha(EG.read_bytes()),model='Normalized RGB. No compression, no YUV conversion.',
                profiles=[develop(name) for name in ('LOG10','LOG12')])
    (HERE/'report/develop.json').write_text(json.dumps(report,indent=2))

