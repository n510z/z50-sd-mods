import numpy as np,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('../sd-menu-wz').resolve()))
from direct4 import *
D=Path('cal')
L=D/'base'
data=np.load(D/'patches.npz')
t=data['t']
P=data['P'].astype(float)
V=np.stack([np.median(data['V'][(t>i*3+.6)&(t<i*3+2.6)],axis=0) for i in range(18)])
meta=json.loads(Path('report/manual-129/analysis.json').read_text(encoding='utf8'))
frames=meta['frames']
if __name__=='__main__':
 for md,obs in [('JPEG',P),('MOV',V)]:
  print(md,'gray',np.round(obs[0,:16].mean(1)).astype(int))
  for i,r in enumerate(frames):
   ref=obs[0]
   if r['arg'].endswith('.Z3D'):ref=samples(L/r['arg'],obs[0]/255)[1]*255
   a=obs[i]
   print(i,r['name'],'off %.2f z3d %.2f gray err'% (abs(a-obs[0]).mean(),abs(a-ref).mean()),np.round((a-ref)[:16].mean(0)).astype(int),'green',a[117].astype(int),ref[117].astype(int))
 for p in L.glob('*.NKC'):
  b=p.read_bytes();print(p,b[:16],np.frombuffer(b,'<u2',206,16)[::14])
