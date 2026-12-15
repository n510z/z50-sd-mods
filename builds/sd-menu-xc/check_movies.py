import av, numpy as np,struct,hashlib,json
from pathlib import Path
log={}
for f in sorted(Path('.').glob('*.MOV'),reverse=True):
 b=f.read_bytes()
 with av.open(str(f)) as c:
  v=c.streams.video[0];v.thread_type='AUTO'
  n=0; pts=[];distinct=set();bot=[]
  for fr in c.decode(v):
   assert not fr.is_corrupt
   n+=1;pts.append(fr.pts)
   arr=np.frombuffer(fr.planes[0],np.uint8).reshape(-1,fr.planes[0].line_size)[:fr.height,:fr.width]
   distinct.add(hashlib.md5(arr[::16,::16].tobytes()).digest())
   bot.append(round(float(arr[-380:,:].std()),2))
   if n in (1,v.frames):fr.reformat(width=480,height=round(480*fr.height/fr.width),format='rgb24').to_image().save(f.stem+str(n)+'.jpg')
  assert pts==sorted(set(pts)) and n==v.frames
  t=b.find(b'tkhd');a=b.find(b'avc1',b.find(b'stsd'))
  log[f.name]=dict(header=b[t-4:t+88].hex(),frames=n,distinct=len(distinct),rate=str(v.average_rate),size=[fr.width,fr.height],bottom_std_min=min(bot),tkhd=[i>>16 for i in struct.unpack_from('>II',b,t+80)],avc1=struct.unpack_from('>HH',b,a+28),sps=v.codec_context.extradata[8:8+int.from_bytes(v.codec_context.extradata[6:8],'big')].hex(),sha256=hashlib.sha256(b).hexdigest())
  print(f,log[f.name],flush=True)
Path('movies.json').write_text(json.dumps(log,indent=2))
