"""Independent float64 evaluation using barycentric weights in a sorted unit cell."""
import struct
import numpy as np
from pack_cube import parse

def reference(source,pixels):
    n,domain,grid=parse(source)
    x=np.clip((pixels.reshape(-1,3)/65535.-domain[0])/(domain[1]-domain[0]),0,1)*(n-1)
    base=np.minimum(x.astype(int),n-2)
    frac=x-base
    dirs=np.argsort(-frac,axis=1)
    idx=(base*[1,n,n*n]).sum(axis=1)
    corners=np.column_stack([idx,idx[:,None]+np.cumsum(np.array([1,n,n*n])[dirs],axis=1)])
    fs=np.take_along_axis(frac,dirs,axis=1)
    weights=-np.diff(fs,prepend=1.,append=0.,axis=1)
    return np.rint(np.clip((grid[corners]*weights[:,:,None]).sum(axis=1),0,1)*65535).astype('<u2').reshape(pixels.shape)


def sample(w=160,h=90,frames=8):
    f,y,x=np.indices((frames,h,w),dtype=float)
    a=x/(w-1)
    b=y/(h-1)
    p=np.stack([a,b,0.5+0.47*np.cos(7*(a-b)+f*.7)],axis=-1)
    bars=np.array([[1,1,1],[1,1,0],[0,1,1],[0,1,0],[1,0,1],[1,0,0],[0,0,1],[.18,.18,.18]])
    p[:,0:h//5,:,:]=bars[np.arange(w)*8//w]
    p[:,4*h//5:,:,:]=a[:,4*h//5:,:,None]
    p[((a-(.25+.5*f/max(frames-1,1)))**2+(b-.5)**2)<.016]=[.85,.52,.26]
    return np.rint(p*65535).astype('<u2')


def stream(p):
    n,h,w,c=p.shape
    assert c==3 and p.dtype==np.dtype('<u2')
    return struct.pack('<4sIII',b'ZR16',w,h,n)+p.tobytes()


def pixels(data):
    magic,w,h,n=struct.unpack_from('<4sIII',data)
    if magic!=b'ZR16' or len(data)!=16+6*w*h*n: raise ValueError('bad or incomplete R16')
    return np.frombuffer(data,'<u2',offset=16).reshape(n,h,w,3)


def encode(p,path,fps=8):
    import av
    n,h,w,_=p.shape
    with av.open(str(path),'w') as out:
        stream=out.add_stream('libx264',rate=fps)
        stream.width=w
        stream.height=h
        stream.pix_fmt='yuv420p'
        stream.options={'crf':'12','preset':'fast'}
        for frame in p:
            src=av.VideoFrame.from_ndarray(np.ascontiguousarray(frame),format='rgb48le')
            for pkt in stream.encode(src): out.mux(pkt)
        for pkt in stream.encode(): out.mux(pkt)
    with av.open(str(path)) as result:
        decoded=[f.to_ndarray(format='rgb24') for f in result.decode(video=0)]
        assert len(decoded)==n and decoded[0].shape==(h,w,3)
    return np.abs(np.array(decoded,dtype=int)-(p.astype(int)+128)//257).mean()
