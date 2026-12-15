"""Prepare a separate Nikon-format playback companion. Source MOVs are only opened for reading."""
from pathlib import Path
import av,struct,hashlib,json,argparse,subprocess,tempfile,os,mmap
import numpy as np
ROOT=Path(__file__).resolve().parent
OG=ROOT.parent/'sd-menu-xm/report/play-20261216-091727/post-play-095110-880196/DSC_0068.MOV'
WIDE=ROOT/'../../emulator/reports/s239-evidence/nr30/camera.mov'
SMALL=ROOT/'../../emulator/reports/s239-evidence/wv-og30/camera.mov'
def check(cond,msg):
 if not cond:raise ValueError(msg)
def fnv(block):
 h=2166136261
 for x in block:h=(h^x)*16777619&0xffffffff
 return f'{h:08X}.MOV'
def u(data,i):return struct.unpack_from('>I',data,i)[0]
def p(v):return struct.pack('>I',v)
def atom(k,data):return p(len(data)+8)+k+data
def boxes(data,lo=0,hi=None):
 hi=len(data) if hi is None else hi
 while lo<hi:
  n=u(data,lo)
  check(n>=8 and lo+n<=hi,'unsupported extended or damaged MOV atom')
  yield data[lo+4:lo+8],lo+8,lo+n
  lo+=n
def parts(data):
 return {k:data[a:b] for k,a,b in boxes(data)}
def table(b):
 check(len(b)==8+4*u(b,4),'expected 32-bit sample table')
 return struct.unpack_from('>'+str(u(b,4))+'I',b,8)
def lst(items):return bytes(4)+p(len(items))+b''.join(map(p,items))
def track(moov,kind):
 for k,i,j in boxes(moov):
  if k!=b'trak':continue
  t=parts(moov[i:j]);md=parts(t[b'mdia'])
  if md[b'hdlr'][8:12]==kind:return parts(parts(md[b'minf'])[b'stbl'])
 raise ValueError('track absent')
def rewrite(data,video,audio,config):
 out=[]
 for k,i,j in boxes(data):
  b=data[i:j]
  if k==b'trak':
   kind=parts(parts(b)[b'mdia'])[b'hdlr'][8:12]
   check(kind in (b'vide',b'soun'),'unexpected extra track')
   b=rebuild(b,video if kind==b'vide' else audio,config if kind==b'vide' else None)
  out.append(atom(k,b))
 return b''.join(out)
def rebuild(data,repl,cfg):
 out=[]
 for k,i,j in boxes(data):
  b=data[i:j]
  if k in repl:b=repl[k]
  elif k in (b'mdia',b'minf',b'stbl'):b=rebuild(b,repl,cfg)
  elif k==b'stsd' and cfg:
   check(b[12:16]==b'avc1' and b[8+u(b,8):]==b'','expected Nikon avc1')
   base=b[16:94]
   extra=parts(b[94:])
   check(b'avcC' in extra,'missing avcC')
   extra[b'avcC']=cfg
   b=b[:8]+atom(b'avc1',base+b''.join(atom(t,v) for t,v in extra.items()))
  out.append(atom(k,b))
 return b''.join(out)
def encode(source,dest):
 args=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-i',str(source),'-map','0:v:0','-an','-fps_mode','passthrough','-c:v','libx264','-threads','5','-preset','veryfast','-profile:v','high','-level:v','5.1','-pix_fmt','yuvj420p','-color_range','pc','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','1','-bf','0','-x264-params','slices=1:aud=1:ref=1','-crf','18','-maxrate','102M','-bufsize','24M','-f','mp4',str(dest)]
 subprocess.run(args,check=True)
def mux(data,out,encoded):
 outer=list(boxes(data))
 check([k for k,*_ in outer]==[b'ftyp',b'moov',b'free',b'mdat'],'expected Nikon MOV with 32-bit offsets')
 moov=data[outer[1][1]:outer[1][2]]
 v=track(moov,b'vide');a=track(moov,b'soun')
 vo=table(v[b'stco']);ao=table(a[b'stco'])
 n=u(v[b'stsz'],8)
 check(n>0 and n<=250000 and u(v[b'stsz'],4)==0 and b'ctts' not in v,'unsupported video timeline')
 check(len(vo)==len(ao) and all(x<y<z for x,y,z in zip(vo,ao,vo[1:]+(len(data),))) and vo[0]==outer[-1][1],'unsupported interleave')
 oldsz=struct.unpack_from('>'+str(n)+'I',v[b'stsz'],12)
 stsc=v[b'stsc']
 pattern={x:y for x,y,d in struct.iter_unpack('>III',stsc[8:]) if d==1}
 check(len(pattern)==u(stsc,4) and 1 in pattern,'unsupported chunk layout')
 with av.open(str(encoded)) as enc, out.open('xb') as writer:
  stream=enc.streams.video[0]
  check(stream.frames==n,'frame count mismatch')
  cfg=stream.codec_context.extradata
  check(cfg[:2]==b'\x01\x64' and cfg[4]&3==3 and cfg[5]&31==1,'expected AVC High, 4-byte NAL sizes')
  pps=8+int.from_bytes(cfg[6:8],'big')
  check(cfg[pps]==1,'expected single PPS')
  cfg=cfg[:pps+3+int.from_bytes(cfg[pps+1:pps+3],'big')]
  check(len(cfg)>16,'config')
  frames=iter(enc.demux(stream))
  # Keep the camera chunk pattern, original PCM and all Nikon metadata.
  # Every new frame has an IDR. Retain the original subset of seek points.
  start=outer[-1][1]
  writer.seek(start)
  newvo=[];newao=[];sizes=[]
  for ix,(v0,a0,a1) in enumerate(zip(vo,ao,vo[1:]+(len(data),)),1):
   if ix in pattern:count=pattern[ix]
   check(sum(oldsz[len(sizes):len(sizes)+count])==a0-v0,'unrecognized video padding')
   newvo.append(writer.tell())
   for j in range(count):
    packet=next(frames);b=bytes(packet)
    check(packet.is_keyframe and packet.size>0 and packet.dts==packet.pts,'non-key video packet')
    pos=0;units=[]
    while pos<len(b):
     size=u(b,pos)
     check(size and pos+4+size<=len(b),'invalid NAL size')
     units.append(b[pos+4]&31);pos+=4+size
    check(5 in units and 1 not in units,'P frame found')
    writer.write(b);sizes.append(len(b))
   newao.append(writer.tell())
   writer.write(data[a0:a1])
  check(len(sizes)==n,'unexpected sample count')
  end=writer.tell()
  video={b'stco':lst(newvo),b'stsz':bytes(8)+p(n)+b''.join(map(p,sizes))}
  audio={b'stco':lst(newao)}
  hdr=data[:outer[0][2]]+atom(b'moov',rewrite(moov,video,audio,cfg))
  check(16<=start-len(hdr) and end<2**32,'file too large')
  writer.seek(0)
  writer.write(hdr+atom(b'free',bytes(start-16-len(hdr)))+p(end-start+8)+b'mdat')
  check(writer.tell()==start,'bad mdat')
  writer.flush();os.fsync(writer.fileno())
 return {'frames':n,'avcc':cfg.hex(),'max_packet':max(sizes),'bytes':end}
def audio(path):
 with av.open(str(path)) as m:
  a=m.streams.audio[0]
  h=hashlib.sha256()
  for pkt in m.demux(a):h.update(bytes(pkt))
  return a.codec_context.name,a.duration,str(a.time_base),h.hexdigest()
def verify(src,dest):
 au=audio(src)
 check(audio(dest)==au,'PCM mismatch')
 with av.open(str(src)) as x,av.open(str(dest)) as y:
  a=x.streams.video[0];b=y.streams.video[0]
  def info(s):return s.frames,s.duration,str(s.time_base),str(s.average_rate),s.codec_context.width,s.codec_context.height
  check(info(a)==info(b),'timing or geometry mismatch')
  a.codec_context.thread_count=b.codec_context.thread_count=3
  diff=[]
  for orig,f in zip(x.decode(a),y.decode(b),strict=True):
   check(f.pts==orig.pts and not f.is_corrupt and f.key_frame and f.pict_type==1 and f.format.name==orig.format.name,'frame mismatch')
   def grid(frame):
    z=frame.planes[0]
    return np.frombuffer(z,np.uint8).reshape(-1,z.line_size)[20:frame.height:40,20:frame.width:40].astype('i2')
   d=abs(grid(orig)-grid(f))
   diff.append([d.mean(),d[-9:].mean()])
  check(len(diff)==a.frames,'missing frames')
  return dict(verified_frames=len(diff),video=info(a),audio=au,all_idr=True,mean_sampled_error=np.mean(diff,axis=0).tolist(),worst_frame_mean_error=np.max(diff,axis=0).tolist())
def prepare(path,base):
 with path.open('rb') as fp:
  head=fp.read(1024)
  check(len(head)==1024 and head[4:8]==b'ftyp' and head[28:32]==b'moov' and head[152:156]==b'tkhd','not a supported Nikon MOV')
  size=(u(head,232)>>16,u(head,236)>>16)
  if size not in ((3840,2560),(4096,2304)):return dict(native=True,size=size,source=path.name)
  target=base/'Z50PLAY'/fnv(head)
  target.parent.mkdir(exist_ok=True,parents=True)
  check(not target.exists(),'output already exists: '+str(target))
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td)
   encode(path,tmp/'frames.mp4')
   with mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as data:
    result=mux(data,tmp/'copy.mov',tmp/'frames.mp4')
    result['source_sha256']=hashlib.sha256(data).hexdigest()
   result.update(verify(path,tmp/'copy.mov'))
   result['file']=target.name
   with (tmp/'copy.mov').open('rb') as src:
    digest=hashlib.file_digest(src,'sha256').hexdigest()
    src.seek(0)
    import shutil
    with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.part',delete=False) as f:
     staged=Path(f.name)
     shutil.copyfileobj(src,f,1024*1024)
     f.flush();os.fsync(f.fileno())
    try:
     with staged.open('rb') as f:check(hashlib.file_digest(f,'sha256').hexdigest()==digest,'copy checksum mismatch')
     if os.name=='nt':staged.rename(target)
     else:os.link(staged,target)
    finally:staged.unlink(missing_ok=True)
    result['sha256']=digest
   return result
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('movies',nargs='+',type=Path)
 ap.add_argument('--destination',type=Path,default=ROOT/'out')
 args=ap.parse_args()
 for source in args.movies:
  info=prepare(source,args.destination)
  print(json.dumps(info,indent=2),flush=True)
  if not info.get('native'):
   (ROOT/'report').mkdir(exist_ok=True)
   (ROOT/'report'/(info['file']+'.json')).write_text(json.dumps(info,indent=2))
