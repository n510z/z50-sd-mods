import io,av,sys,json,struct
from pathlib import Path
from collections import Counter
B=Path(__file__).resolve().parent
out=B/'report/investigate-20261216-000041'
ref=json.loads((out/'card_history.json').read_text())['DSC_0055.MOV']['avcc']
data={}
for ln in sys.stdin:
 p=Path(ln.strip())
 try:
  with p.open('rb') as f:
   prefix=b''
   for _ in range(20):
    hdr=f.read(8)
    if len(hdr)!=8:break
    n,k=struct.unpack('>I4s',hdr)
    if n<8:break
    if k in (b'ftyp',b'moov') and n<8000000:prefix+=hdr+f.read(n-8)
    else:f.seek(n-8,1)
    if k==b'moov':break
   if b'moov' not in prefix:raise ValueError('no moov')
  with av.open(io.BytesIO(prefix+b'\0\0\0\x08mdat'),format='mov') as m:
   v=m.streams.video[0]
   d=dict(w=v.width,h=v.height,frames=v.frames,fps=str(v.average_rate),seconds=float(v.duration*v.time_base),same_avcc_as_0055=v.codec_context.extradata.hex()==ref)
   if v.width==3216 and v.height==2160:
    print(str(p),d['frames'],d['seconds'],d['same_avcc_as_0055'],flush=True)
    pos=prefix.find(b'stsz')
    if pos!=-1:
     size,count=struct.unpack_from('>II',prefix,pos+8)
     if not size and count==v.frames:
      sizes=struct.unpack_from('>'+str(count)+'I',prefix,pos+16)
      d.update(min_sample=min(sizes),max_sample=max(sizes),bytes_sum=sum(sizes))
   data[str(p)]=d
 except Exception as e:data[str(p)]=dict(error=str(e)[:80])
print(len(data),Counter(d.get('error','ok') for d in data.values()))
(out/'archive.json').write_text(json.dumps(data,indent=2))
