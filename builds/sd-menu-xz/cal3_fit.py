"""Final small-signal joint fit for the SD Picture Control menu."""
from pathlib import Path
exec(Path('cal2_fit.py').read_text(encoding='utf-8-sig').split('dest=W/')[0])
from cal3_data import U,src,t,A,F,E,Z,interval,times,log
from fit_sectors import HW
out=U/'card/MODS/LUTS'
shutil.copytree(W/'card',U/'card',dirs_exist_ok=True)
oldfiles=json.loads((W/'installed-picker.json').read_text())['files']
for k,h in oldfiles.items():
 assert hashlib.sha256((W/'card'/k).read_bytes()).hexdigest()==h
assert all(np.array_equal(target(i,F[0]),E[i]) for i in range(1,18))
# Check neutral shifts against the second JPEG run. Do not include held frames.
valid=[i for i in range(1,18) if mae((F[i]-F[0]-p[i]+p[0])[:14])<3.5]
assert valid==[1,4,5,6,8,9,10,13,14,15,16,17]
prior=[2,3,7]
def evidence(i):
 items=[(p,'P',decode((K1/f'CP{i:02d}.D4P').read_bytes()),'JPEG')]
 if i in valid:items.append((F,'V',Z[i],'MOV172'))
 elif i in prior:items.append((v,'V',decode((K1/f'CV{i:02d}.D4P').read_bytes()),'MOV171'))
 return items
def predict_delta(x,pr,after,mode):
 # Include existing changes from prior captures before fitting a residual.
 J=response(x,pr,mode)
 dc=np.array([np.interp(K8/255,C,q)*255 for q in after[1]-pr[1]])
 return J@dc.ravel()+255*(forward(x/255,(pr[0],pr[1],after[2],pr[3]))-forward(x/255,pr))
def basis(x,pr,mode,i):
 # Twelve periodic, overlapping sector controls. Separate luma, saturation,
 # hue, and monotone per-channel tone. Preserve monochrome exactly.
 nr=12
 aa=np.arange(nr)*32/nr
 Wt=np.maximum(0,1-abs((np.arange(32)[:,None]-aa+16)%32-16)/(32/nr))
 J=response(x,pr,mode)
 m,c,h,g=pr
 z=interp(x/255,c)@T.T@m.T
 base=finish(z,h,g)
 hh=[]
 for ty in range(3):
  for b in Wt.T:
   tmp=h.astype(float).copy()
   if ty==0:
    tmp[4,HW]+=b*5*np.cos(np.arange(32)*np.pi/16)
    tmp[5,HW]+=b*5*np.sin(np.arange(32)*np.pi/16)
   elif ty==1:tmp[:4,HW]*=(1+b*5/256)
   else:
    tmp[0,HW]+=h[1,HW]*b*5/256;tmp[1,HW]-=h[0,HW]*b*5/256
    tmp[2]=-tmp[1];tmp[3]=tmp[0]
   hh.append((finish(z,tmp,g)-base)*255/5)
 return np.concatenate([J,np.stack(hh,axis=2)],axis=2),Wt
def design(i):
 q=Z[i];arr=[]
 for obs,mode,prof,tag in evidence(i):
  x=obs[0]
  J,H=basis(x,q,mode,i)
  e=obs[i]-target(i,x)+predict_delta(x,prof,q,mode)
  weights=np.ones((144,3));weights[:16]=2.5;weights[128:135]=1.65
  weights[(x>=250)|(x<5)]*=.35
  if tag=='MOV171':weights*=.8
  arr.append((J,e,weights))
 return np.concatenate([a[0] for a in arr]),np.concatenate([a[1] for a in arr]),np.concatenate([a[2] for a in arr]),H
def adjust(q,i,J,e,wt,H,train):
 n=len(K8)
 sm=np.diff(np.eye(n),2,axis=0)
 per=np.eye(12)-np.roll(np.eye(12),1,axis=0)
 r=np.zeros((J.shape[2],)*2)
 r[:3*n,:3*n]=np.kron(np.eye(3),np.diag([200,12,4,3,2,2,2,2,2,3,6,20,500])+18*sm.T@sm)
 r[3*n:,3*n:]=np.kron(np.diag([1.,1.35,2.5]),np.eye(12)*1.5+4*per.T@per)
 if i in (12,13):r[:3*n,:3*n]+=np.eye(3*n)*1e6
 a=J[train].reshape(-1,len(r));b=-e[train].ravel()
 coef=np.zeros(len(r))
 for _ in range(3):
  w=wt[train].ravel()/np.maximum(1,abs(a@coef-b)/7)
  coef=np.linalg.solve((a.T*w)@a+r,(a.T*w)@b)
 m,c,h,g=q
 d=coef[:3*n].reshape(3,n).clip(-4.0,4.0)
 d[:,0]=d[:,-1]=0
 if i==10:d[:]=d.mean(0)
 if i in (12,13):d[:]=0 # keep calibrated neutral ramp on false-colour profiles
 curve=np.maximum.accumulate(np.clip(c+np.array([np.interp(C*255,K8,q) for q in d])*.66/255,0,1),axis=1)
 u=coef[3*n:].reshape(3,12)
 u[0]=u[0].clip(-38,38);u[1]=u[1].clip(-22,22);u[2]=u[2].clip(-12,12)
 y,sat,angle=u@H.T*.62
 tmp=h.astype(float).copy()
 tmp[4,HW]+=y*np.cos(np.arange(32)*np.pi/16)
 tmp[5,HW]+=y*np.sin(np.arange(32)*np.pi/16)
 tmp[0,HW]+=(sat*h[0,HW]+angle*h[1,HW])/256
 tmp[1,HW]+=(sat*h[1,HW]-angle*h[0,HW])/256
 tmp[2]=-tmp[1];tmp[3]=tmp[0]
 new=quantize(m,curve,np.rint(tmp).astype(int),g)
 assert np.all(np.diff(new[1],axis=1)>=0) and np.max(abs(new[2]))<1024
 return new
def score(i):
 J,e,w,H=design(i)
 q=Z[i]
 val=[]
 for fold in range(4):
  train=np.arange(len(e))%4!=fold
  new=adjust(q,i,J,e,w,H,train)
  for j,(obs,mode,prof,tag) in enumerate(evidence(i)):
   msk=~train[:144];err=e[j*144:j*144+144]
   after=err+predict_delta(obs[0],q,new,mode)
   val.append([mae(err[msk]),mae(after[msk]),mae(err[msk][:4]),mae(after[msk][:4])])
 scores=np.mean(val,axis=0)
 split=np.mean(np.array(val).reshape(4,-1,4),axis=0)
 chosen=scores[1]<scores[0]-.05 and scores[3]<scores[2]+.2 and np.all(split[:,1]<split[:,0]+.05)
 new=adjust(q,i,J,e,w,H,np.ones(len(e),bool)) if chosen else q
 return new,scores,bool(chosen)
records=[]
for i in range(1,18):
 new,scores,chosen=score(i)
 fname=f'ZC{i:02d}'
 path=out/(fname+'.D4P')
 blob=encode((out/(fname+'.Z3D')).read_bytes()[-4:],new)
 assert all(np.array_equal(v,k) for v,k in zip(decode(blob),new))
 path.write_bytes(blob)
 record=dict(i=i,name=names[i],video=round(float(mae(F[i]-E[i])),3),photo=round(float(mae(p[i]-target(i,p[0]))),3),source=evidence(i)[-1][-1],changed=chosen,model=scores.tolist(),delta=round(float(mae(F[i]-F[i-1])),3),stable=round(float(mae(interval(A,i)-F[i])),3),start=times[i])
 records.append(record)
 print(i,names[i],record['source'],np.round(scores,2),chosen,np.max(abs(Z[i][1]-new[1]))*255,np.max(abs(Z[i][2]-new[2])))
(U/'results.json').write_text(json.dumps(records,indent=1))
with (U/'samples.csv').open('w',newline='',encoding='utf-8-sig') as f:
 wr=csv.writer(f,delimiter=';')
 wr.writerow(['profile','time sec','source used','patch','R off','G off','B off','R MOV172','G MOV172','B MOV172','R target','G target','B target'])
 for r in records:
  i=r['i']
  for j in range(144):wr.writerow([names[i],times[i],r['source'],j+1,*F[0,j],*F[i,j],*E[i,j].round(2)])
print('mean valid',np.mean([row['video'] for row in records if row['source']=='MOV172']))
