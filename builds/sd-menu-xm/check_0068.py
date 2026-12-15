from check_play_once import *
from s208_wi import handles,storage
import av,io,struct,hashlib
import numpy as np
with camera() as cam:
 c=lc.Cam(cam)
 b=c.prop(0x5001);print('battery',b)
 assert cam.device_info()['model'].strip()=='Z 50' and b>=30 and c.prop(0xd1a6)==1 and read(cam,10)[0]==0
 print('quality desc',cam.read(0x1014,(0xd0a7,))[0][:64].hex(),'free',storage(cam)[0]['free'])
 for h in sorted(handles(cam),reverse=True)[:10]:
  info,rc=cam.read(0x1008,(h,))
  if rc[0]!=0x2001:continue
  name=info[53:53+2*info[52]].decode('utf-16le').strip('\0')
  if name!='DSC_0068.MOV':continue
  n=struct.unpack_from('<I',info,8)[0]
  assert n==next(x for x in json.loads((p/'movies.json').read_text()) if x['name']==name)['bytes']
  f=io.BytesIO()
  while f.tell()<n:
   k=min(4194304,n-f.tell())
   data,rc=cam.read(0x101b,(h,f.tell(),k))
   assert rc[0]==0x2001 and len(data)==k
   f.write(data)
  break
 else:raise RuntimeError('missing')
r=dict(name=name,sha256=hashlib.sha256(f.getbuffer()).hexdigest(),frames=0,corrupt=0)
f.seek(0)
diff=[]
with av.open(f,format='mov') as m:
 v=m.streams.video[0];r.update(width=v.codec_context.width,height=v.codec_context.height,duration=float(v.duration*v.time_base),rate=str(v.average_rate))
 for frame in m.decode(video=0):
  r['frames']+=1
  r['corrupt']+=int(frame.is_corrupt)
  assert frame.width==3840 and frame.height==2560
  y=np.frombuffer(frame.planes[0],np.uint8).reshape(-1,frame.planes[0].line_size)[:2560,:3840:4]
  diff.append(np.abs(np.diff(y.astype('i2'),axis=0)).mean(axis=1))
  if r['frames'] in (1,25,51):frame.reformat(width=720,height=480,format='rgb24').to_image().save(p/('0068-%d.png'%r['frames']))
d=np.array(diff);r.update(max_mean_jump_lower=float(d[:,2159:].mean(0).max()),mean_jump_2160=float(d[:,2159].mean()),mean_jump_lower=float(d[:,2159:].mean()),peak_y=int(d[:,2159:].mean(0).argmax()+2160))
(p/'decoded-0068.json').write_text(json.dumps(r,indent=2))
print(r)
