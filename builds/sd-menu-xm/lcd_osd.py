from check_play_once import *
import numpy as np
from PIL import Image
def osd(cam,tag):
 a=[]
 for cmd,n in [(5,40),(6,20)]:
  raw=b''.join(xm.request(cam,cmd,t)[1][128:17408] for t in range(n))
  a.append(np.frombuffer(raw,np.uint8))
 col=a[0].reshape(480,360,4)
 y=col[:,:,:2].reshape(480,720)
 uv=col[:,:,2:].repeat(2,axis=1)
 img=Image.frombytes('YCbCr',(720,480),np.dstack([y,uv]).tobytes()).convert('RGB')
 dst=Image.new('RGB',(720,480),(25,25,25))
 dst.paste(img,(0,0),Image.fromarray(a[1].reshape(480,720)))
 dst.save(p/(tag+'.png'))
if __name__=='__main__':
 with camera() as cam:
  c=lc.Cam(cam)
  assert cam.device_info()['model'].strip()=='Z 50' and c.prop(0x5001)>=30 and c.prop(0xd1a6)==1 and read(cam,10)[0]==0
  osd(cam,sys.argv[1])
