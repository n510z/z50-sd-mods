from cal_video import *
import hashlib,sys,shutil
D=Path('cal')
L=D/'base'
L.mkdir(exist_ok=True)
for f in Path('E:/MODS/LUTS').glob('*.*'):
 if f.is_file():shutil.copyfile(f,L/f.name)
photo=json.loads(Path('report/manual-129/analysis.json').read_text(encoding='utf8'))
info=json.loads(Path('report/manual-129/info.json').read_text())
for r in photo['frames']:
 fp=Path('E:/DCIM/100NZ_50')/('DSC_%04d.JPG'%r['id'])
 assert hashlib.sha256(fp.read_bytes()).hexdigest()==info[str(r['id'])]['sha']
assert (D/'LUT00001.TXT').read_bytes().decode().splitlines()==Path('report/manual-129/LUT00001.TXT').read_text().splitlines()
log=(D/'VID00002.TXT').read_text()
steps=re.findall(r'^(\d+) ms  (\S+)  (.+?)  mask=(\d+)',log,re.M)
assert [s[1] for s in steps]==[r['arg'] for r in photo['frames']] and 'DONE 18' in log
src=np.array([[0,0],[16,0],[16,9],[0,9]])
dst=np.array([[117,73],[855,45],[871,444],[144,505]])
A=[];B=[]
for (x,y),(u,v) in zip(src,dst):
 A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
 B.extend([u,v])
H=np.r_[np.linalg.solve(A,B),1].reshape(3,3)
pos=[]
for i in range(144):
 x,y,z=H@[i%16+.5,i//16+.5,1];pos.append((round(x/z),round(y/z)))
xx,yy=np.array(pos).T
def med(im,r):
 sq=im[yy[:,None,None]+np.arange(-r,r)[:,None],xx[:,None,None]+np.arange(-r,r)[None,:]]
 return np.median(sq,axis=(1,2))
from av.video.reformatter import VideoReformatter
rf=VideoReformatter()
frames=[];times=[]
for i,f in enumerate(c.decode(s)):
 if i%5 or (i>1400 and i%25):continue
 im=rf.reformat(f,width=960,height=540,format='rgb24',src_colorspace=Colorspace.ITU709).to_ndarray()
 times.append(float(f.time));frames.append(med(im,7))
 if i%250==0:print(i,flush=True)
np.savez(D/'patches.npz',t=times,V=frames,P=np.array([r['actual'] for r in photo['frames']]),pos=pos)
print('largest changes')
diff=np.abs(np.diff(frames,axis=0)).mean(axis=(1,2))
print([(times[i+1],round(float(diff[i]),2))for i in sorted(np.argsort(diff)[-20:])])
