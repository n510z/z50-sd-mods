from make import *
import colorsys
R=D/'report'
arm=json.loads((R/'arm.json').read_text())
hist=np.load(R/'samples.npz')
raw=hist['rgb']/255
n=hist['count']
random=np.random.default_rng(1630).random((65536,3))
def load_imp(stem):
 r=np.load(R/(stem+'.npz'))
 q=r['hs'][:12:2].astype(int)
 q=((q+2048)%4096)-2048
 cv=r['cv'][::2,:65]/4096
 gain=r['g'][2,:257]/1024
 assert np.all(np.diff(cv)>=0)
 def apply(x):
  z=np.column_stack([np.interp(x[:,k],C,cv[k]) for k in range(3)])@T.T
  y,u,v=z.T
  idx=(np.arctan2(v,u)*16/np.pi)%32
  k=idx.astype(int);t=idx-k
  a,b,c,d,e,f=(q[:,HW[k%32]]*(1-t)+q[:,HW[(k+1)%32]]*t)/256
  Y=y+e*u+f*v
  sat=np.interp(Y,np.arange(257)/256,gain)
  return np.column_stack((Y,(a*u+b*v)*sat,(c*u+d*v)*sat))@TI.T
 return apply
def summary(p,model,x,counts=None):
 ref=samples(p,x)[1]
 m=model(x)
 err=abs(ref-np.clip(m,0,1))*255
 worst=err.max(axis=1)
 clip=np.any((m<0)|(m>1),axis=1)
 if counts is None:counts=np.ones(len(x),int)
 return dict(samples=int(counts.sum()),mean=round(float(np.average(err.mean(axis=1),weights=counts)),3),
             p95=round(float(np.quantile(np.repeat(worst,counts),.95)),3),max=round(float(worst.max()),3),
             clip_pct=round(float(100*np.average(clip,weights=counts)),4))
def rgb(x):return np.clip(np.rint(x*255),0,255).astype(int)
def check(i,y):
 a=dict(zip(chips,y))
 leaf,sky,skin,red,grey,shade,white=[a[k] for k in ['leaf','sky','skin','red','grey','shade','white']]
 assert skin[0]>skin[1]>skin[2] and red[0]>max(red[1:])+70
 if i==0:
  for k in ['leaf','green','pine','olive']:assert a[k][0]>max(a[k][1:])+26
  assert sky[2]>sky[1]>sky[0] and np.ptp(grey)<=1
 if i==1:
  for k in ['leaf','green','pine']:assert min(a[k][0],a[k][2])>a[k][1]+20
  assert a['yellow'][0]>a['yellow'][2]>a['yellow'][1] and sky[1]>sky[0]+45 and abs(sky[1]-sky[2])<30
 if i==2:assert shade[2]>shade[0]+13 and a['lamp'][0]>a['lamp'][1]>a['lamp'][2]
 if i==3:assert grey[0]>grey[1]>grey[2] and np.mean(grey)>135 and skin[1]>150
 if i==4:assert np.mean(shade)<40 and np.ptp(white)<=1 and np.ptp(grey)<=1
 if i==5:assert np.ptp(grey)<=1 and np.ptp(white)<=1 and np.mean(white)<225
out=[]
for i,name in enumerate(names):
 stem='LUT%02d'%(i+2)
 p=D/'card'/(stem+'.Z3D')
 b=(p.with_suffix('.D4P')).read_bytes()
 assert b[4:8]==p.read_bytes()[-4:]
 a=arm['profiles'][i]
 assert a['live_same'] and not a['blocked'] and a['name']==p.name and a['sha256']==hashlib.sha256(b).hexdigest()
 m=load_imp(stem)
 cube=np.loadtxt(D/'cube'/(name.replace(' ','_')+'.cube'),skiprows=5)
 assert cube.shape==(33**3,3) and abs(cube-samples(p)[1]).max()<1.e-7
 x=np.array(list(chips.values()))/255
 screen=rgb(m(x))
 reference=rgb(samples(p,x)[1])
 target=rgb(forward(x,profile(i)))
 check(i,screen);check(i,reference)
 ramp=np.tile(np.linspace(0,1,1025)[:,None],(1,3))
 assert np.all(np.diff(m(ramp)@T[0])>=-1e-5)
 if i in (0,5):assert np.ptp(m(ramp),axis=1).max()<1e-5
 r=dict(slot=stem,name=name,footage=summary(p,m,raw,n),stress=summary(p,m,random),
        chips=dict(zip(chips,np.stack([rgb(x),target,reference,screen],axis=1).tolist())))
 print(name,r['footage'],r['stress'])
 out.append(r)
(R/'metrics.json').write_text(json.dumps(out,indent=2))

