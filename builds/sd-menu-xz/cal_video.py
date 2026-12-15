import av, numpy as np,json,re
from pathlib import Path
from av.video.reformatter import Colorspace
D=Path('cal')
video=Path('E:/DCIM/100NZ_50/DSC_0150.MOV')
for k in ('VID00002.TXT','LUT00001.TXT'):
 (D/k).write_bytes((Path('E:/MODS/LOGS')/k).read_bytes())
c=av.open(str(video))
s=c.streams.video[0]
s.cctx.thread_type='AUTO'
def frameat(sec):
 c.seek(int(sec/s.time_base),stream=s)
 return next(f for f in c.decode(s) if f.time>=sec)
def rgb(f,w=960,h=540):
 return f.reformat(width=w,height=h,format='rgb24',src_colorspace=Colorspace.ITU709).to_ndarray()
if __name__=='__main__':
 from PIL import Image
 for t in (1,31,43,55):
  f=frameat(t);Image.fromarray(rgb(f)).save(D/('frame%d.png'%t))
