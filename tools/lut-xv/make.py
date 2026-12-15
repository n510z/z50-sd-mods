"""XV looks. Native D4P1 relative to Standard, with matching Z3D1 and .cube."""
from colors import *
names=['AEROCHROME','LOMO PURPLE','CINESTILL 800T','PORTRA 400','KODAK 2383','ALEXA 709']
def crc(b):return struct.pack('<I',binascii.crc32(b))
def profile(i):
 # Curves in 0..255 code values on a uniform 9-knot grid.
 # Smooth monotonic cubic interpolation into the 65-knot hardware tables.
 tone=[
 [4,28,61,96,131,165,198,227,250],
 [7,30,61,94,129,164,197,225,248],
 [4,24,56,91,129,165,197,226,250],
 [9,37,72,106,140,172,200,226,247],
 [3,21,54,92,132,172,207,232,250],
 [4,29,65,101,136,169,198,223,243]][i]
 cast=[
 [[0,0,0],[0,0,0],[0,0,0]],
 [[1,1,1],[0,0,0],[2,2,1]],
 [[-2,-9,-10,-9,-6,-3,1,3,2],[1,3,4,5,5,3,1,0,-1],[5,13,16,14,10,6,2,-2,-4]],
 [[1,3,6,7,8,7,5,3,2],[0,1,2,2,2,2,1,0,0],[1,0,-3,-5,-6,-7,-7,-6,-4]],
 [[0,-3,-5,-4,0,2,2,0,0],[0,1,2,1,0,0,0,0,0],[1,5,7,5,0,-3,-2,0,0]],
 [[0,0,0],[0,0,0],[0,0,0]]][i]
 def spline(offset):
  a=np.array(tone)+np.interp(C[::8],np.linspace(0,1,len(offset)),offset)
  d=np.diff(a); assert min(d)>0
  slopes=np.r_[d[0],2*d[:-1]*d[1:]/(d[:-1]+d[1:]),d[-1]]
  k=np.minimum((C*8).astype(int),7);t=C*8-k
  return (a[k]+(a[k+1]-a[k])*t*t*(3-2*t)+t*(1-t)*((1-t)*slopes[k]-t*slopes[k+1]))/255
 curves=np.stack([spline(off) for off in cast])
 # Columns: CbCr sector, desired output sector, chroma scale, change in Y per unit chroma.
 knots=[
 [(0,0,.97,0),(8,8,.97,0),(11,11,.99,0),(13,13,.96,0),(14,13.7,.93,0),(15,13,.84,.02),(16,10.3,.88,.04),(17,8.8,.98,.09),(19,8.1,1,.17),(21,7.7,.98,.23),(23,7.3,.94,.23),(24,7.3,.90,.18),(25,7.5,.88,.14),(26,7.6,.86,.09),(27,26.6,.86,-.04),(29,28.5,.99,-.09),(32,32,.97,0)],
 [(0,-2,.85,0),(3,1,.85,.01),(6,6,.90,0),(9,9,.99,.01),(11,10.3,.92,.02),(12,9.5,.88,.02),(14,6.9,.91,.04),(16,5.5,.88,.03),(18,4.8,.94,0),(21,3.7,1,-.03),(23,3.1,.98,-.04),(24,2.7,.92,-.03),(25,1.5,.78,.01),(26,25.7,.81,.04),(28,26,.91,.08),(30,27,.9,.12),(32,30,.85,0)],
 [(0,0,.93,0),(5,5.8,.92,0),(9,8.7,1,.02),(11,10.6,1,.02),(14,12.9,.93,0),(19,20.5,.79,-.05),(23,24,.84,-.05),(27,26.8,.95,-.04),(30,29.3,.96,-.01),(32,32,.93,0)],
 [(0,0,.82,0),(7,7,.89,0),(9,9.3,.91,.02),(11,10.8,.94,.045),(14,13.6,.84,.02),(17,16.5,.77,.04),(20,19.6,.77,.03),(23,23.4,.78,.02),(27,26.7,.86,.01),(30,29.2,.83,.02),(32,32,.82,0)],
 [(0,0,.96,0),(5,5.5,.94,0),(9,9,1.0,-.02),(11,10.8,1,.025),(14,13.6,.95,.04),(18,17.4,.84,-.04),(21,21.5,.83,-.07),(25,25.3,.92,-.04),(28,27.5,1.01,-.06),(30,29.5,1,-.03),(32,32,.96,0)],
 [(0,0,.91,0),(6,6.25,.91,0),(9,9.15,.94,.03),(11,10.9,.98,.05),(14,13.85,.91,.015),(18,18,.86,0),(21,21.2,.85,-.015),(24,24,.89,0),(28,27.75,.94,.015),(30,29.8,.91,0),(32,32,.91,0)]][i]
 x,o,g,d=np.array(knots).T
 q=np.zeros((6,32))
 for j in range(32):
  dest,gain,dy=[np.interp(j,x,k) for k in [o,g,d]]
  # Retain tonal detail in highly saturated foliage, and taper to the
  # untouched cyan sector rather than folding the colour wheel in one step.
  if i==0:
   dy=np.interp(j,[0,12,14,16,18,20,23,25,26,27,32],[0,0,-.13,-.34,-.41,-.36,-.20,.04,.06,-.06,0])
   gain*=np.interp(j,[0,12,15,18,21,24,25,27,32],[1,1,.94,.9,.84,.86,1,1,1])
   if j==26:gain=.50
   if j==27:gain=.53
  if i==1:
   dy=np.interp(j,[0,11,13,16,20,22,24,26,28,32],[0,0,-.17,-.38,-.38,-.30,-.1,0,.08,0])
   gain*=np.interp(j,[0,11,14,17,20,23,25,32],[1,1,.82,.88,.88,.85,1,1])
   if j==25:gain=.5
   if j==26:gain=.54
  phi=j*np.pi/16; theta=(j-dest)*np.pi/16
  a=gain*np.cos(theta);b=gain*np.sin(theta)
  q[:,HW[j]]=256*np.array([a,b,-b,a,dy*np.cos(phi),dy*np.sin(phi)])
 gain=[[.98,1,.98,.68,.51],[.97,1,.98,.72,.52],[.88,.97,1,1,.94],[.89,.96,.99,.96,.90],[.88,.99,1.03,1,.93],[.94,1,1,.94,.83]][i]
 return np.eye(3),curves,q,np.array(gain)
def generate():
 (D/'cube').mkdir(exist_ok=True)
 (D/'card').mkdir(exist_ok=True)
 mod=(D.parents[1]/'builds/sd-menu-wz/kit/MOD10.Z50').read_bytes()
 n=33
 x=np.indices((n,n,n))[::-1].reshape(3,-1).T/(n-1)
 for i,name in enumerate(names):
  stem=f'LUT{i+2:02d}'
  mod=mod.replace(('|LUT %02d'%(i+2)).encode(),b'|'+name.encode())
  mat,cv,hs,g=profile(i)
  native=quantize(mat,cv,np.rint(hs).astype(int),g)
  y=forward(x,native)
  body=struct.pack('<4s7I',b'Z3D1',n,0,0,0,65535,65535,65535)+np.rint(y*65535).astype('<i4').tobytes()
  (D/'card'/(stem+'.Z3D')).write_bytes(body+crc(body))
  b=encode(crc(body),native)
  (D/'card'/(stem+'.D4P')).write_bytes(b)
  assert all(np.array_equal(a,t) for a,t in zip(decode(b),native))
  with (D/'cube'/(name.replace(' ','_')+'.cube')).open('w',encoding='ascii',newline='\n') as f:
   f.write(f'TITLE "Z50 {name} - Standard SDR"\n# Original creative interpretation for display RGB. Not a Log input.\nLUT_3D_SIZE 33\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
   np.savetxt(f,np.rint(y*65535)/65535,fmt='%.7f')
  print(name,'clip',round(100*np.any((y==0)|(y==1),axis=1).mean(),1))
  colors=forward(np.array(list(chips.values()))/255,native)
  print(' '.join(k+'='+''.join('%02x'%round(v*255) for v in z) for k,z in zip(chips,colors) if k in ['leaf','pine','olive','sky','skin','yellow','red','grey','shade','white']))
 (D/'card/MOD10.Z50').write_bytes(mod)
if __name__=='__main__':generate()

