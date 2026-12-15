"""Only parse Nikon MOV sample tables. Never start capture or read image/audio samples."""
from pathlib import Path
import sys,struct,json,av,io
sys.path.insert(0,'../s174-tools')
from s208_wi import camera,lc,handles
out=Path("report/investigate-20261216-000041")
results={}
with camera() as cam:
 c=lc.Cam(cam)
 assert cam.device_info()['model'].strip()=='Z 50' and c.prop(0x5001)>=30
 for h in sorted(handles(cam)):
  info,r=cam.read(0x1008,(h,))
  if r[0]!=0x2001:continue
  name=info[53:53+2*info[52]].decode('utf-16le').strip('\0')
  size=struct.unpack_from('<I',info,8)[0]
  if not (name.startswith('DSC_') and name.endswith('.MOV')):continue
  assert c.prop(0x5001)>=30
  def get(a,n):
   d,resp=cam.read(0x101b,(h,a,n))
   assert resp[0]==0x2001 and len(d)==n
   return d
  a=0
  prefix=b''
  for _ in range(16):
   if a+8>size:break
   hdr=get(a,8)
   n,k=struct.unpack_from('>I4s',hdr)
   if n<8 or n>size-a:break
   if k in (b'ftyp',b'moov') and n<4000000:prefix+=get(a,n)
   if k==b'moov':break
   a+=n
  if b'moov' in prefix:
   with av.open(io.BytesIO(prefix+b'\0\0\0\x08mdat'),format='mov') as m:
    v=m.streams.video[0]
    t=prefix.find(b'mvhd')
    tm=struct.unpack_from('>I',prefix,t+8)[0] if t>=0 else None
    results[name]=dict(size=size,w=v.width,h=v.height,count=v.frames,rate=str(v.average_rate),seconds=float(v.duration*v.time_base),avcc=v.codec_context.extradata.hex(),bps=v.bit_rate,tm=tm)
    if v.width==3216:print(name,v.height,v.frames,float(v.duration*v.time_base),str(v.average_rate),tm,flush=True)
  else:results[name]=dict(error='no moov')
  (out/'card_history.json').write_text(json.dumps(results,indent=2))
print('total',len(results))
