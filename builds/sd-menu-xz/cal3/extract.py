import numpy as np, av,json,sys,re
from pathlib import Path
from PIL import Image
from av.video.reformatter import Colorspace,VideoReformatter
D=Path('cal3')
sd=Path('E:/DCIM/100NZ_50')
def grid(dst):
 A=[];b=[]
 for (x,y),(u,v) in zip([(0,0),(16,0),(16,9),(0,9)],dst):
  A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);b.extend([u,v])
 H=np.r_[np.linalg.solve(A,b),1].reshape(3,3)
 pos=[]
 for i in range(144):
  x,y,z=H@[i%16+.5,i//16+.5,1];pos.append((round(x/z),round(y/z)))
 return np.array(pos).T
def med(im,pos,r):
 xx,yy=pos
 sq=im[yy[:,None,None]+np.arange(-r,r)[:,None],xx[:,None,None]+np.arange(-r,r)[None,:]]
 return np.median(sq,axis=(1,2))

from hashlib import sha256
import shutil
log=Path('E:/MODS/LOGS/VID00004.TXT')
shutil.copyfile(log,D/log.name)
p=sd/'DSC_0172.MOV'
c=av.open(str(p));s=c.streams.video[0];s.cctx.thread_type='AUTO';rf=VideoReformatter()
assert (s.width,s.height,float(s.average_rate),s.cctx.colorspace,s.cctx.color_range)==(3840,2160,25,1,2)
pos=grid([[113,83],[830,52],[840,461],[130,477]])
V=[];core=[];t=[]
for i,f in enumerate(c.decode(s)):
 if i>1380 and i%25:continue
 a=rf.reformat(f,width=960,height=540,format='rgb24',src_colorspace=Colorspace.ITU709).to_ndarray()
 t.append(float(f.time));V.append(med(a,pos,6));core.append(med(a,pos,3))
 if i in [1400,2000,2750]:
  np.savez(D/'partial.npz',t=t,V=V,core=core)
  print(i,flush=True)
assert i+1==2940
np.savez(D/'patches.npz',t=t,V=V,core=core)
diff=np.abs(np.diff(V,axis=0)).mean((1,2))
print([(t[i+1],round(float(diff[i]),2)) for i in np.where(diff>.75)[0]][:60])
