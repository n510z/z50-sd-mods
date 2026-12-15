from cal_data import *
W=Path('cal2')
K1=D/'card/MODS/LUTS'
n=np.load(W/'patches.npz')
p=n['P']
v=np.stack([np.median(n['V'][(n['t']>=3*j+.8)&(n['t']<=3*j+2.6)],axis=0) for j in range(18)])
names=[r['name'] for r in frames];names[3:7]=['FLAT 10 SDR','FLAT 12 SDR','CINE SDR','WARM SDR']
def target(i,base):
 return samples(K1/('CP%02d.Z3D'%i),base/255)[1]*255
def mae(x):return np.mean(np.abs(x))
if __name__=='__main__':
 for i in range(1,18):
  print('%02d %-16s old %.1f P %.1f / V %.1f / fromOFF %.1f %.1f / gray'%(i,names[i],mae(P[i]-target(i,P[0])),mae(p[i]-target(i,p[0])),mae(v[i]-target(i,v[0])),mae(p[i]-p[0]),mae(v[i]-v[0])),(p[i,9]-p[0,9]).astype(int),(v[i,9]-v[0,9]).astype(int))
 print('last stills',mae(p[18]-p[0]),mae(p[19]-p[0]),'last movies',mae(v[11]-v[16]))
 print('gray',p[0,:16].mean(1).astype(int),v[0,:16].mean(1).astype(int))
