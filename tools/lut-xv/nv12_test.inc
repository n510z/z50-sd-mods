from colors import chips,samples
from test_live import Y,UV
from make import names
rgb=np.array(list(chips.values()))
# 20 constant colour patches, passed as NV12 to the on-camera picker.
yuv=(rgb@np.array([[66,-38,112],[129,-74,-94],[25,112,-18]])+128)//256+[16,128,128]
cols=np.minimum(np.arange(768)//36,19)
u.mem_write(Y,np.tile(yuv[cols,0],(404,1)).astype('u1').tobytes())
u.mem_write(UV,np.tile(yuv[cols[::2],1:].reshape(-1),(202,1)).astype('u1').tobytes())
L,U,V=yuv.T
input_rgb=np.stack([298*(L-16)+409*(V-128),298*(L-16)-100*(U-128)-208*(V-128),298*(L-16)+516*(U-128)],axis=1)
input_rgb=np.clip((input_rgb+128)//256,0,255)
def inspect(m,n):
 if m.events and m.events[0]=='ok' and m.waits[-1]==30:
  sample=np.frombuffer(m.osd()[0],np.uint8).reshape(480,360,4)[240,9::18,:].astype(int)
  y=sample[:,0]-16;cb=sample[:,2]-128;cr=sample[:,3]-128
  m.frame=np.stack([1.164*y+1.596*cr,1.164*y-.392*cb-.813*cr,1.164*y+2.017*cb],axis=1).round().clip(0,255).astype(int)
  m.label=m.text(0)
 m.script(m,n)
m.on_wait=inspect
