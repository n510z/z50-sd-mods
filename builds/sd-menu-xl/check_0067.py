from inspect_xl import *
import hashlib,numpy as np
folder=D/'report/physical-play-20261216-012607'
last=json.loads((folder/'last-movies.json').read_text())[-1]
with camera() as cam:
 c=lc.Cam(cam)
 assert cam.device_info()['model'].strip()=='Z 50' and c.prop(0x5001)>=30 and read(cam,10)[0]==0
 for h in sorted(handles(cam),reverse=True)[:10]:
  info,rc=cam.read(0x1008,(h,))
  if rc[0]!=0x2001:continue
  name=info[53:53+2*info[52]].decode('utf-16le').strip('\0')
  if name!=last['name']:continue
  n=struct.unpack_from('<I',info,8)[0]
  assert n==last['bytes']==32077143
  f=io.BytesIO()
  while f.tell()<n:
   count=min(4*1024*1024,n-f.tell())
   block,r=cam.read(0x101b,(h,f.tell(),count))
   assert r[0]==0x2001 and len(block)==count
   f.write(block)
  print('read',n,flush=True)
  break
 else:raise RuntimeError('0067 unavailable')
r=dict(name=last['name'],sha256=hashlib.sha256(f.getbuffer()).hexdigest(),frames=0,corrupt=0,pts=[],luma=[])
f.seek(0)
with av.open(f,format='mov') as m:
 v=m.streams.video[0];a=m.streams.audio[0]
 r.update(width=v.codec_context.width,height=v.codec_context.height,fps=str(v.average_rate),duration=float(v.duration*v.time_base),audio=float(a.duration*a.time_base))
 for frame in m.decode(video=0):
  r['frames']+=1
  r['corrupt']+=int(frame.is_corrupt)
  r['pts'].append(frame.pts)
  y=np.frombuffer(frame.planes[0],np.uint8).reshape(-1,frame.planes[0].line_size)[:frame.height,:frame.width]
  r['luma'].append([round(float(y[a:b:4,::4].std()),2) for a,b in [(2000,2160),(2160,2400),(2400,2560)]])
  if r['frames'] in (1,23,45): frame.reformat(width=720,height=480,format='rgb24').to_image().save(folder/('movie-%02d.png'%r['frames']))
r['pts_step']=sorted(set(np.diff(r['pts']).tolist()))
(folder/'decoded.json').write_text(json.dumps(r,indent=2))
print({k:v for k,v in r.items() if k not in ('pts','luma')})
