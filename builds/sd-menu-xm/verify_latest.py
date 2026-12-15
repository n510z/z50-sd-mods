from check_play_once import *
from s208_wi import handles
import struct,hashlib,tempfile,av
folder=p/'xm-og30'
movie=json.loads((folder/'latest.json').read_bytes())
original=movie['name']
with tempfile.TemporaryFile() as f:
 with camera() as cam:
  c=lc.Cam(cam)
  assert cam.device_info()['model'].strip()=='Z 50' and c.prop(0x5001)>=30 and read(cam,10)[0]==0
  for h in sorted(handles(cam),reverse=True)[:10]:
   info,rc=cam.read(0x1008,(h,))
   if rc[0]!=0x2001:continue
   name=info[53:53+2*info[52]].decode('utf-16le').strip('\0')
   if name!=original:continue
   n=struct.unpack_from('<I',info,8)[0]
   assert n==movie['bytes'] and 0<n<1700000000
   sha=hashlib.sha256();i=0
   while f.tell()<n:
    if i%20==0:
     b=c.prop(0x5001)
     print(f.tell(),n,'battery',b,flush=True)
     assert b>=30 and read(cam,10)[0]==0
    k=min(4194304,n-f.tell())
    data,rc=cam.read(0x101b,(h,f.tell(),k))
    assert rc[0]==0x2001 and len(data)==k
    sha.update(data);f.write(data);i+=1
   break
  else:raise RuntimeError('missing')
 r=dict(name=original,sha256=sha.hexdigest(),bytes=n,frames=0,corrupt=0)
 f.seek(0)
 print('decode',flush=True)
 with av.open(f,format='mov') as m:
  v=m.streams.video[0];a=m.streams.audio[0]
  v.thread_type='AUTO'
  r.update(width=v.codec_context.width,height=v.codec_context.height,fps=str(v.average_rate),duration=float(v.duration*v.time_base),audio=float(a.duration*a.time_base),sample_rate=a.codec_context.sample_rate,bitrate=v.bit_rate)
  pts=[]
  for frame in m.decode(video=0):
   r['frames']+=1;r['corrupt']+=int(frame.is_corrupt)
   pts.append(frame.pts)
  r['pts_step']=sorted(set(b-a for a,b in zip(pts,pts[1:])))
  r['complete']=bool(r['frames']==v.frames and len(r['pts_step'])==1 and r['pts_step'][0]>0 and not r['corrupt'])
 print(r,flush=True)
 (folder/'verified.json').write_text(json.dumps(r,indent=2))
