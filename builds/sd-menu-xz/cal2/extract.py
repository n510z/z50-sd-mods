import numpy as np, av,json,sys,re
from pathlib import Path
from PIL import Image
from av.video.reformatter import Colorspace,VideoReformatter
D=Path('cal2')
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
P=[];iso=[]
pos=grid(np.array([[102,108],[581,81],[592,354],[116,373]])*4)
for i in range(151,171):
 im=Image.open(sd/f'DSC_{i:04}.JPG')
 iso.append(im.getexif().get_ifd(34665)[34855])
 im.draft('RGB',(2600,1650))
 assert im.size==(2784,1856)
 P.append(med(np.asarray(im),pos,18))
print('ISO',iso,flush=True)
np.save(D/'p.npy',P)
c=av.open(str(sd/'DSC_0171.MOV'));s=c.streams.video[0];s.cctx.thread_type='AUTO';rf=VideoReformatter()
pos=grid([[140,99],[802,60],[815,437],[158,462]])
V=[];t=[]
for i,f in enumerate(c.decode(s)):
 if i%5 or (i>950 and i%25): continue
 a=rf.reformat(f,width=960,height=540,format='rgb24',src_colorspace=Colorspace.ITU709).to_ndarray()
 t.append(float(f.time));V.append(med(a,pos,6))
np.savez(D/'patches.npz',P=P,t=t,V=V,iso=iso)
diff=np.abs(np.diff(V,axis=0)).mean((1,2))
print([(t[i+1],round(float(diff[i]),2)) for i in np.where(diff>.7)[0]])
