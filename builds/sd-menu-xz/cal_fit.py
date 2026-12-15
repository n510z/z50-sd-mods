"""Build paired XZ D4P calibrations. Calculated predictions are not retakes."""
from cal_data import *
import csv,struct,binascii,hashlib
from fit_sectors import HW
O=D/'card/MODS/LUTS'
O.mkdir(exist_ok=True,parents=True)
ids=[i for i,r in enumerate(frames) if r['arg'].endswith('.Z3D')]
profiles={i:decode((L/frames[i]['arg']).with_suffix('.D4P').read_bytes()) for i in ids}
names=[r['name'] for r in frames]
names[3:7]=['FLAT 10 SDR','FLAT 12 SDR','CINE SDR','WARM SDR']
def crc(b):return struct.pack('<I',binascii.crc32(b))
def mae(a):return round(float(np.mean(abs(a))),3)
def model(obs,idx):
 # Infer the mapping from encoded middle grey to the ISP's curve abscissa,
 # and the gain of a small code-value change. Fit only common ramps.
 # No exposure adjustment inferred from the four ISO 140 JPEGs.
 curves=np.stack([profiles[i][1] for i in idx])
 X=np.linspace(0,255,256)
 shifts=np.stack([np.interp(X,C*255,r-C)*255 for r in curves.reshape(-1,65)])
 y=obs[0,:16].mean(axis=1)
 u=[];g=[]
 for k,val in enumerate(y):
  target=(obs[idx,k]-obs[0,k]).ravel()
  prior=np.interp(val,[0,20,60,110,145,190,255],[0,28,61,80,96,121,255])
  gains=((target@shifts+8)/(np.square(shifts).sum(0)+4)).clip(.8,3)
  score=np.abs(target[:,None]-shifts*gains).mean(0)+.008*(X-prior)**2
  j=np.argmin(score);u.append(j);g.append(gains[j])
 def smooth(q):return np.convolve(np.pad(q,1,mode='edge'),[.22,.56,.22],'valid')
 y,u,g=y[:14],np.maximum.accumulate(smooth(u)[:14]),smooth(g)[:14]
 x=np.r_[0,y,225,255]
 return x,np.r_[0,u,160,255],np.r_[1,g,1.25,1]
models={'P':model(P,[8,9,11,14,15,16,17]),'V':model(V,[2,11,16])}
# Matrix, colour angles and chroma gains are preserved. Local linearization
# only estimates the response to corrections, anchored to the measured frame.
K8=np.array([0,4,8,12,16,20,24,28,32,40,48,56,64])*255/64
def response(x,pr,mode):
 m,cv,h,g=pr
 y,u,w=models[mode]
 coord=np.interp(x,y,u)
 gain=np.interp(x,y,w)
 # Do not extrapolate the bright clipped end of the screen ramp.
 gain*=np.interp(x,[0,12,205,242,255],[.25,.9,1,.5,.15])
 b=x+gain*(255*interp(coord/255,cv)-coord)
 def out(z):return finish(z/255@T.T@m.T,h,g)*255
 J=[]
 for j in range(3):
  d=np.eye(3)[j]*1.5
  grad=(out(b+d)-out(b-d))/3
  weights=np.column_stack([np.interp(coord[:,j],K8,k) for k in np.eye(len(K8))])
  J.append(grad[:,:,None]*gain[:,j,None,None]*weights[:,None,:])
 return np.concatenate(J,axis=2)
def fitcurve(x,pr,mode,err,i,train):
 J=response(x,pr,mode)
 n=len(K8)
 z=np.eye(n);l=np.kron(np.eye(3),np.diff(z,2,axis=0))
 penalty=np.diag(np.tile([500,6,2,1,1,1,1,1,1.5,3,8,20,500],3))+12*l.T@l
 weights=np.ones(len(x))
 weights[:16]=2.5;weights[128:135]=1.6
 if i in (7,12,13):weights[np.ptp(x,axis=1)>60]*=.3
 weights[~train]=0
 a=J.reshape(-1,3*n);b=-err.ravel()
 delta=np.zeros(3*n)
 for _ in range(3):
  wt=np.repeat(weights,3)/np.maximum(1,abs(a@delta-b)/10)
  delta=np.linalg.solve((a.T*wt)@a+penalty,(a.T*wt)@b)
 if i==10:delta=np.tile(delta.reshape(3,-1).mean(0),3)
 delta=delta.reshape(3,-1).clip(-13,13)*.78
 delta[:,0]=delta[:,-1]=0
 m,c,h,g=pr
 corr=np.array([np.interp(255*C,K8,q) for q in delta])/255
 v=np.maximum.accumulate((c+corr).clip(0,1),axis=1)
 newcv=np.rint(v*4096)/4096
 actual=np.stack([np.interp(K8,C*255,r)*255 for r in newcv-c])
 pred=err+J@actual.ravel()
 return (m,newcv,h,g),pred
def hueadjust(x,pr,err,i,train):
 # Very dark rendered foliage in the two false-colour looks and IR.
 # Fit a broad hue-dependent luminance lift, attenuated outside foliage.
 if i not in (7,12,13):return pr,err
 m,c,h,g=pr
 z=interp(x/255,c)@T.T@m.T
 a=(np.arctan2(z[:,2],z[:,1])*16/np.pi)%32
 chroma=np.linalg.norm(z[:,1:],axis=1)*255
 valid=train & (a>14)&(a<26)&(chroma>24)
 slope=float(np.median((-err[valid].mean(1))/chroma[valid])) if valid.any() else 0
 profile=np.interp(np.arange(32),[0,13,16,19,23,26,31],[0,0,.65,1,1,0,0])*np.clip(slope*.65,0,.36)
 hs=h.copy()
 theta=np.arange(32)*np.pi/16
 hs[4,HW]+=np.rint(profile*np.cos(theta)*256).astype(int)
 hs[5,HW]+=np.rint(profile*np.sin(theta)*256).astype(int)
 new=(m,c,hs,g)
 return new,err+(forward(x/255,new)-forward(x/255,pr))*255
def sdr(i,mode):
 # New display-referred looks. Do not substitute the native NKC tables for
 # a video measurement. Build gentle ramps, using the fitted gain of each mode.
 target=np.array([
 [13,51,82,110,137,162,186,210,236],
 [20,57,87,114,139,161,184,207,229],
 [5,30,60,93,127,162,196,226,250],
 [2,33,65,97,129,161,193,224,252]])[i-3]
 y,u,w=models[mode]
 x=np.interp(255*C,u,y)
 dy=np.interp(x,np.arange(9)*255/8,target)-x
 shift=np.zeros((3,65))
 if i==6:shift=np.array([10,1,-8])[:,None]*np.sin(np.pi*x/255)
 cv=C+(dy+shift)/np.interp(x,y,w)/255
 h=np.zeros((6,32),int);h[0]=h[3]=256
 gain=np.full(5,[.86,.79,.99,.98][i-3])
 pr=quantize(np.eye(3),np.maximum.accumulate(cv.clip(0,1),axis=1),h,gain)
 xx=np.indices((33,33,33))[::-1].reshape(3,-1).T/32
 yy=np.stack([np.interp(xx[:,k]*255,np.arange(9)*255/8,target) for k in range(3)],axis=1)
 if i==6:yy+=np.array([10,1,-8])*np.sin(np.pi*xx)
 yy=(yy@Y)[:,None]*(1-gain[0])+yy*gain[0]
 b=struct.pack('<4s7I',b'Z3D1',33,0,0,0,65535,65535,65535)+np.rint(yy.clip(0,255)*257).astype('<i4').tobytes()
 return pr,b+crc(b)
result=[]
valid=(np.arange(144)%4==2)
for mode,obs in [('P',P),('V',V)]:
 x=obs[0]
 for i in range(1,18):
  r=frames[i]
  stem='C'+mode+('%02d'%i)
  row=dict(mode=mode,i=i,name=names[i],src=r['arg'],stem=stem,observed=obs[i].tolist(),off=x.tolist(),change=mae(obs[i]-x))
  if i in ids:
   path=L/r['arg'];body=path.read_bytes()
   tgt=samples(path,x/255)[1]*255
   err=obs[i]-tgt
   source='direct'
   if mode=='V' and i not in [2,11,16]:
    # The REC RGB curve is stale on these intervals. Transfer from the
    # independently measured JPEG only, anchored to the MOV baseline.
    err=P[i]-samples(path,P[0]/255)[1]*255
    source='transfer'
   if i in (1,2) and (mode=='P' or source=='transfer'):
    # Do not bake Auto ISO's common luminance offset into channel curves.
    err=err-.65*np.mean(err[:16],axis=1).mean()
   def solve(train):
    p,e=fitcurve(x,profiles[i],mode,err,i,train)
    return hueadjust(x,p,e,i,train)
   _,test=solve(~valid)
   pr,est=solve(np.ones(144,bool))
   row.update(kind=source,measured=mae(obs[i]-tgt),ref=tgt.tolist(),model_input=mae(err[valid]),model_output=mae(test[valid]),predicted=(tgt+est).clip(0,255).round(1).tolist())
   print(stem,names[i],source,row['measured'],row['model_input'],row['model_output'])
  else:
   pr,body=sdr(i,mode)
   row.update(kind='sdr')
  blob=encode(body[-4:],pr)
  (O/(stem+'.Z3D')).write_bytes(body);(O/(stem+'.D4P')).write_bytes(blob)
  assert np.min(np.diff(decode(blob)[1],axis=1))>=0
  result.append(row)
(D/'results.json').write_text(json.dumps(dict(rows=result,domain={k:np.array(v).tolist() for k,v in models.items()})))
with (D/'measurements.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Mode','Index','Original','Cal file','Method','Patch','R OFF','G OFF','B OFF','R measured','G measured','B measured','R target','G target','B target'])
 for r in result:
  for j,p in enumerate(meta['patches']):
   w.writerow([r['mode'],r['i'],r['src'],r['stem'],r['kind'],p['name'],*r['off'][j],*r['observed'][j],*(np.round(r['ref'][j],2) if 'ref' in r else ['']*3)])
