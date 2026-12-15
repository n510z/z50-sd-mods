"""Independent NKC reference using bin lookup and integer round-to-nearest."""
import numpy as np
import struct, zlib
from build import HERE,LUT,CARD,sha

def log_reference(stem,method):
    def curve(file):
        return np.frombuffer(file.read_bytes(),'<u2',205,16).astype(np.int64)
    x,y=curve(LUT/'STOCK.NKC'),curve(CARD/(stem+'.NKC'))
    assert method['profile']==stem and method['curve_sha256']==sha(y.astype('<u2').tobytes())
    assert x[-1]==y[-1]==29271 and x[0]==y[0]==0
    assert np.all(np.diff(x)>=0) and np.all(np.diff(y)>=0)
    sample=(np.arange(33)*x[-1]+16)//32
    i=np.searchsorted(x,sample).clip(1,204)
    width=x[i]-x[i-1]
    v=y[i-1]+((sample-x[i-1])*(y[i]-y[i-1])+width//2)//width.clip(min=1)
    t=(65535*v+x[-1]//2)//x[-1]
    b,g,r=np.indices((33,33,33))
    rgb=t[np.stack((r,g,b),-1)].reshape(-1,3)
    blob=struct.pack('<4sI6i',b'Z3D1',33,0,0,0,65535,65535,65535)+rgb.astype('<i4').tobytes()
    out=HERE/'report'/stem
    out.mkdir(exist_ok=True)
    src=out/(stem+'.cube')
    np.savetxt(src,rgb/65535,header='LUT_3D_SIZE 33',comments='',fmt='%.12f')
    return src,blob+struct.pack('<I',zlib.crc32(blob))


def verify_lcd(folder,src_cube):
    from PIL import Image
    from reference import reference
    def load(tag):
        return np.asarray(Image.open(folder/('mon-'+tag+'.png')).convert('RGB'),dtype=int)
    def bars(img):
        return np.median(img[180:210].reshape(-1,8,90,3),axis=(0,2))
    original=load('original')
    baseline=bars(original)
    assert baseline.std()>70
    stats={}
    for tag,src in [('infrared',HERE/'looks/IRVIBES.cube'),('flat',src_cube),('developed',None)]:
        img=load(tag)
        expected=reference(src,baseline*257)/257 if src else baseline
        err=float(np.mean(abs(bars(img)-expected)))
        assert err<3,(tag,err)
        stats[tag+'_bars_mae']=err
        # Ignore the moving white target, measure the static grey ramp.
        a,b=[np.median(x[221:258],axis=0) for x in (original,img)]
        valid=(a.min(axis=1)<250)&(b.min(axis=1)<250)
        assert valid.sum()>500
        expected=reference(src,a*257)/257 if src else a
        diff=np.abs(b[valid]-expected[valid]).mean()
        assert diff<3,(tag,diff)
        stats[tag+'_ramp_mae']=float(diff)
        stats[tag+'_ramp_change']=float(np.mean(abs(b[valid]-a[valid])))
    assert stats['flat_ramp_change']>5 and stats['developed_ramp_change']<1
    assert stats['infrared_bars_mae']<3
    # Exclude the moving marker, AF indicators and the progress display.
    spiral=load('spiral')
    r,g,b=np.moveaxis(spiral,-1,0)
    yellow=(r>170)&(g>122)&(b<142)&(r-g>14)
    stats['gold_pixels']=int(yellow[50:420].sum())
    assert stats['gold_pixels']>1200,stats
    return stats
