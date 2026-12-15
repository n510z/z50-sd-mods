from pathlib import Path
import av,sys,struct,hashlib,os,shutil,tempfile,time,json,re
import numpy as np
ROOT=Path(__file__).resolve().parent
def digest(f):
 with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def pack(fr,w,h):
 t=fr.reformat(width=w,height=h,format='yuv422p',interpolation='AREA')
 z=np.empty((480,360,4),dtype=np.uint8)
 z[:]=(16,16,128,128)
 sub=z[(480-h)//2:(480-h)//2+h,(720-w)//4:(720-w)//4+w//2]
 for i,p in enumerate(t.planes):
  arr=np.frombuffer(p,np.uint8).reshape(-1,p.line_size)[:h,:p.width]
  if i==0:sub[:,:,:2]=arr.reshape(h,w//2,2)
  else:sub[:,:,1+i]=arr
 return z.tobytes()
def convert(path,dest):
 name=path.stem.upper()
 if not re.fullmatch('[A-Z0-9_]{8}',name):raise ValueError(name)
 output=dest/(name+'.XPV')
 with av.open(str(path)) as m:
  s=m.streams.video[0];s.thread_type='AUTO';s.thread_count=4
  x,y=s.codec_context.width,s.codec_context.height
  w=min(720,round(480*x/y/4)*4);h=min(480,round(720*y/x/2)*2)
  us=round(1000000/s.average_rate)
  if not (16000<=us<=100000 and 1<=s.frames<=6000 and s.duration*s.time_base<170):raise ValueError((x,y,us,s.frames))
  header=struct.pack('<4sIII8s',b'XPV1',s.frames,us,691200,name.encode()).ljust(512,b'\0')
  with output.open('xb') as f:
   f.write(header);i=0
   for i,fr in enumerate(m.decode(video=0),1):
    if fr.is_corrupt:raise ValueError(name)
    f.write(pack(fr,w,h))
  if i!=s.frames or output.stat().st_size!=512+691200*i:raise ValueError((name,i,s.frames))
  return dict(name=name,frames=i,source=[x,y],display=[w,h],us=us,source_sha=digest(path),sha=digest(output))
def run(files,dest):
 dest.mkdir(exist_ok=False)
 if not 1<=len(files)<=63 or len({p.stem for p in files})!=len(files):raise ValueError('1..63 unique names')
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  for p in files:
   t=time.monotonic()
   try:
    q=Path(td)/p.name;shutil.copyfile(p,q)
    v=convert(q,dest)
    rows.append(v)
    print(v['name'],v['source'],v['frames'],round(time.monotonic()-t,1),flush=True)
    q.unlink()
   except Exception as e:
    print('skip',p,repr(e),flush=True)
 if not rows:raise ValueError('no frames')
 idx=struct.pack('<4sI8x',b'XPV1',len(rows))+b''.join(struct.pack('<8s8x',r['name'].encode()) for r in rows)
 (dest/'LIST.XPI').write_bytes(idx.ljust(1024,b'\0'))
 (dest.parent/'index.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':
 run([Path(x) for x in sys.argv[2:]],Path(sys.argv[1]))
