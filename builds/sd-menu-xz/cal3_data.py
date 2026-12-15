from pathlib import Path
from cal2_data import *
import re,csv,hashlib
U=Path('cal3')
src=W/'card/MODS/LUTS'
log=(U/'VID00004.TXT').read_text()
times=np.array([int(q) for q in re.findall(r'^(\d+) ms  ',log,re.M)])/1000
assert len(times)==18 and 'DONE 18' in log and log.count('CHK ')==72
assert re.findall(r' ms  (\S+)  ',log)==['OFF']+[f'ZC{i:02d}.Z3D' for i in range(1,18)]
raw=np.load(U/('patches.npz' if (U/'patches.npz').exists() else 'partial.npz'))
t=raw['t'];A=raw['V']
def interval(a,i,lo=1.05,hi=2.7):
 return a[(t>=times[i]+lo)&(t<=times[i]+hi)]
F=np.stack([np.median(interval(A,i),axis=0) for i in range(18)])
E=np.stack([target(i,F[0]) if i else F[0] for i in range(18)])
Z=[None]+[decode((src/f'ZC{i:02d}.D4P').read_bytes()) for i in range(1,18)]
if __name__=='__main__':
 print('frames',len(A),'core difference',mae(A-raw['core']),'grey',F[0,:16].mean(1).astype(int))
 print('index change, err, instability, RGB shift @ gray, error in skin and green, nearest reference')
 for i in range(1,18):
  ds=[mae(F[i]-x) for x in E]
  print(i,names[i],np.round([mae(F[i]-F[i-1]),mae(F[i]-E[i]),mae(interval(A,i)-F[i])],2),(F[i,9]-F[0,9]).astype(int),np.round([mae((F[i]-E[i])[128:135]),mae((F[i]-E[i])[112:121])],1),np.argsort(ds)[:2])
 print('gray shifts',np.rint((F-F[0])[:,:16].mean(1)).astype(int).tolist())
 print('pre vs final',[(i,round(float(mae(interval(A,i,.25,.7)-F[i])),1)) for i in range(1,18)])
