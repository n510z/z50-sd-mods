"""Profile-only test for the measured XA pair; no camera or card I/O."""
from pathlib import Path
import numpy as np,json,sys,struct,binascii,hashlib,zipfile
from pair import crops,observe
import build_xa as xa
sys.path.insert(0,str(xa.WY))
from selective import coeff,HW
from fit_sectors import predict,samples
from direct4 import decode,encode,C
def sha(b):return hashlib.sha256(b).hexdigest()
def crc(b):return struct.pack('<I',binascii.crc32(b))
def revised():
    q=coeff()
    # Preserve the response for the measured top and shoulder. Avoid the
    # nearly -2x chroma multiplier in dark green/teal. Limit to 0.875x in
    # the measured interval and taper towards the untouched blue endpoint.
    for i,g,w in [(22,1.04,1),(23,.95,1),(24,.875,1),(25,.875,1),(26,.875,1),(27,.875,.6)]:
        theta=(i-9.15)*np.pi/16
        a=1-w+w*g*np.cos(theta)
        b=w*g*np.sin(theta)
        q[:4,HW[i]]=np.rint(256*np.array([a,b,-b,a]))
    return q
def files():
    old=coeff()
    q=revised()
    assert set(np.flatnonzero(np.any(q!=old,axis=0)))==set(HW[22:28])
    assert abs(q).max()<=256 and np.array_equal(q[1],-q[2]) and np.array_equal(q[0],q[3])
    n=33
    x=np.indices((n,n,n))[::-1].reshape(3,-1).T/(n-1)
    body=struct.pack('<4s7I',b'Z3D1',n,0,0,0,65535,65535,65535)+np.rint(65535*predict(x,q)).astype('<i4').tobytes()
    data=body+crc(body)
    d=encode(crc(body),(np.eye(3),np.tile(C,(3,1)),q,np.ones(5)))
    assert np.array_equal(decode(d)[2],q) and data[-4:]==d[4:8] and crc(d[:-4])==d[-4:]
    return {'IRVIBES.Z3D':data,'IRVIBES.D4P':d}
if __name__=='__main__':
    target=files()
    out=xa.HERE/'ir2'
    out.mkdir(exist_ok=True)
    for n,b in target.items():(out/n).write_bytes(b)
    log={'camera_verified':False,'firmware':xa.sha(xa.FW.read_bytes()),'crc':{n:b[-4:][::-1].hex() for n,b in target.items()},'model':{}}
    for name,arr in crops('off2').items():
        pred=predict(arr/255,revised())*255
        cube=samples(out/'IRVIBES.Z3D',arr/255)[1]*255
        result={'off':arr.mean(axis=0).round(1).tolist(),'IR2_model':pred.mean(axis=0).round(1).tolist(),'IR2_cube':cube.mean(axis=0).round(1).tolist()}
        if name in ('body','shoulder','top'):
            for est in (pred,cube):
                r,g,b=est.mean(axis=0)
                assert r>max(g,b)+10
        else:assert abs(pred-arr).mean()<1.2
        print(name,result)
        log['model'][name]=result
    for name,items in [('XA-IR2.zip',target),('XA-IR-original.zip',{n:(xa.WY/'kit'/n).read_bytes() for n in target})]:
        z=xa.HERE/'out'/name
        with zipfile.ZipFile(z,'w') as archive:
            for f,b in items.items():archive.writestr(zipfile.ZipInfo(f,(2026,12,15,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(z) as archive:
            assert archive.testzip() is None and {f:archive.read(f) for f in archive.namelist()}==items
        log[name]={'sha256':sha(z.read_bytes()),'files':{f:sha(b) for f,b in items.items()}}
    print(log['crc'])
    (xa.HERE/'report/ir2.json').write_text(json.dumps(log,indent=2))
