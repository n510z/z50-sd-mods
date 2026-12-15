"""Selective red look. Use a common transform for preview and IMP."""
from fit_sectors import HW, predict
from direct4 import encode,C
import struct,binascii,numpy as np
def coeff():
    q=np.zeros((6,32),dtype=int)
    q[0]=q[3]=256
    # Counterclockwise input hue in Cb/Cr. Keep scene neutrals, skin,
    # yellow and blue at identity. Taper at the edges of green/teal.
    for i,weight in [(17,.12),(18,.54),(19,.91),*[(k,1.) for k in range(20,27)],(27,.38)]:
        theta=i*np.pi/16
        out=9.15*np.pi/16
        gain=1.12+0.84*np.clip((i-20)/5,0,1)
        a=1-weight+weight*gain*np.cos(theta-out)
        b=weight*gain*np.sin(theta-out)
        delta=-.66*weight*np.clip((24-i)/3,0,1)
        q[:,HW[i]]=np.rint(256*np.array([a,b,-b,a,delta*np.cos(theta),delta*np.sin(theta)]))
    return q
def make_ir(card):
    q=coeff()
    n=33
    rgb=np.indices((n,n,n))[::-1].reshape(3,-1).T/(n-1)
    body=struct.pack('<4s7I',b'Z3D1',n,0,0,0,65535,65535,65535)+np.rint(65535*predict(rgb,q)).astype('<i4').tobytes()
    crc=struct.pack('<I',binascii.crc32(body))
    (card/'IRVIBES.Z3D').write_bytes(body+crc)
    (card/'IRVIBES.D4P').write_bytes(encode(crc,(np.eye(3),np.tile(C,(3,1)),q,np.ones(5))))
