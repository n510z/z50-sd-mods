from pathlib import Path
import numpy as np,struct,capstone
def fw(v):return Path('../sd-menu-'+v.lower()+'/out/EG1630'+v+'.BIN').read_bytes()
base=0x10020000
w=fw('WV')
x=fw('XE')
def delta(w,x,a,b):
 j=np.nonzero(np.frombuffer(w,'u1',b-a,a-base)!=np.frombuffer(x,'u1',b-a,a-base))[0]+a
 if len(j):
  for g in np.split(j,np.where(np.diff(j)>12)[0]+1):
   i=g[0]&~3; n=(g[-1]+4&~3)-i
   print('%08x %4d'%(i,n),*[f[i-base:i-base+min(n,16)].hex() for f in (w,x)])
if __name__=='__main__':
 delta(w,x,base,0x11e13000)
 print('WV vs WW')
 delta(w,fw('WW'),base,0x11e17e00)
