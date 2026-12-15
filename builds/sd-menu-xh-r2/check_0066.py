"""Read a single existing MOV, decode it in memory and keep only metadata."""
from inspect_xh import *
import hashlib
def existing():
 with camera() as cam:
  c=lc.Cam(cam)
  assert cam.device_info()['model'].strip()=='Z 50' and c.prop(0x5001)>=30 and read(cam,10)[0]==0
  for h in sorted(handles(cam),reverse=True)[:10]:
   info,rc=cam.read(0x1008,(h,))
   if rc[0]!=0x2001:continue
   name=info[53:53+2*info[52]].decode('utf-16le').strip('\0')
   if name!='DSC_0066.MOV':continue
   n=struct.unpack_from('<I',info,8)[0]
   assert n==22322699
   v=io.BytesIO()
   while v.tell()<n:
    length=min(n-v.tell(),4194304)
    part,rc=cam.read(0x101b,(h,v.tell(),length))
    assert rc[0]==0x2001 and len(part)==length
    v.write(part)
   print(name,n,c.prop(0x5001),flush=True)
   v.seek(0)
   return v
  raise RuntimeError('No DSC_0066')
def inspect(f,decode=True):
 with av.open(f,format='mov') as m:
  v=m.streams.video[0]; a=m.streams.audio[0]
  x=dict(codec=v.codec_context.name,fps=str(v.average_rate),size=[v.codec_context.width,v.codec_context.height],config=v.codec_context.extradata.hex(),frames=v.frames,duration=float(v.duration*v.time_base),bitrate=v.bit_rate,audio=a.codec_context.name,sound_sec=float(a.duration*a.time_base),timebase=str(v.time_base))
  packets=[];timestamps=[]; corrupt=0
  for pkt in m.demux(v):
   if pkt.size:packets.append([pkt.pts,pkt.size,pkt.is_keyframe,pkt.is_corrupt])
   if decode:
    for frame in pkt.decode():
     timestamps.append(frame.pts)
     corrupt+=int(frame.is_corrupt)
  x.update(keyframes=[i for i,r in enumerate(packets) if r[2]],packet_errors=sum(int(r[3]) for r in packets),packets=len(packets))
  if decode:
   x.update(decoded=len(timestamps),corrupt_frames=corrupt,pts=timestamps,step=sorted({b-a for a,b in zip(timestamps,timestamps[1:])}))
  return x
f=existing()
r=dict(name='DSC_0066.MOV',sha256=hashlib.sha256(f.getbuffer()).hexdigest(),current=inspect(f),wv_0055=inspect(str(D/'../../emulator/reports/s239-evidence/wv-og30-long/camera.mov'),False))
(D/'report/compare-0066.json').write_text(json.dumps(r,indent=2))
print(r)
