from log_xl import *
from s208_wi import handles,storage
import av,io,struct
sys.path.insert(0,str(D.parent/'sd-menu-xa'))
from read_xa import read_lut
def state(cam):
 c=lc.Cam(cam)
 b=c.prop(0x5001)
 if b is None or b<30:raise RuntimeError('battery')
 d=dict(battery=b,props={hex(a):c.prop(a,4) for a in (0xd1a6,0xd1f0,0xd1a2,0xd0a0,0xd0a4,0xd0a7)})
 for k in labels:d.update(zip(labels[k],read(cam,k)))
 return d
def movies(cam):
 for h in sorted(handles(cam))[-9:]:
  info,r=cam.read(0x1008,(h,))
  if r[0]!=0x2001:continue
  name=info[53:53+2*info[52]].decode('utf-16le').strip('\0')
  n=struct.unpack_from('<I',info,8)[0]
  if not name.endswith('.MOV'):continue
  def get(a,k):
   part,r=cam.read(0x101b,(h,a,k))
   assert r[0]==0x2001 and len(part)==k
   return part
  a=0;pre=b''
  for _ in range(16):
   if a+8>n:break
   l,t=struct.unpack('>I4s',get(a,8))
   if l<8 or l>n-a:break
   if t in (b'ftyp',b'moov') and l<4000000:pre+=get(a,l)
   if t==b'moov':break
   a+=l
  if b'moov' not in pre:yield dict(name=name,size=n,error='moov');continue
  with av.open(io.BytesIO(pre+b'\0\0\0\x08mdat'),format='mov') as m:
   v=m.streams.video[0]
   yield dict(name=name,bytes=n,width=v.width,height=v.height,fps=str(v.average_rate),frames=v.frames,duration=v.duration*float(v.time_base),bps=v.bit_rate,avcc=v.codec_context.extradata.hex())
if __name__=='__main__':
 p=D/'report'/datetime.datetime.now().strftime('observed-%Y%m%d-%H%M%S.json')
 with camera() as cam:
  info=cam.device_info()
  assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
  print(info['model'],info['version'],lc.Cam(cam).prop(0x5001),flush=True)
  d=state(cam)
  p.write_text(json.dumps(d,indent=2))
  print({k:hex(v) if isinstance(v,int) else v for k,v in d.items()})
  d['lut']=read_lut(cam.send)
  print(d['lut'].get('saved_name'),d['lut'].get('effect'))
  d['movies']=[]
  for x in movies(cam):
   d['movies'].append(x)
   print(x['name'],x.get('width'),x.get('height'),x.get('frames'),x.get('duration'),x.get('bps'))
  d['events']=movie_events(lc.Cam(cam))
  p.write_text(json.dumps(d,indent=2))
  print(p)
