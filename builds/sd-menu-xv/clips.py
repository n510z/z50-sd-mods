import struct
def boxes(f,start,end):
 while start+8<=end:
  f.seek(start);size,kind=struct.unpack('>I4s',f.read(8));head=8
  if size==1:size=struct.unpack('>Q',f.read(8))[0];head=16
  elif size==0:size=end-start
  if size<head:break
  yield kind,start+head,start+size
  start+=size
def video(path):
 with path.open('rb') as f:
  end=path.stat().st_size
  moov=next(((a,b) for k,a,b in boxes(f,0,end) if k==b'moov'),None)
  if not moov:return dict(error='no moov (clip not finalised)')
  for k,a,b in boxes(f,*moov):
   if k!=b'trak':continue
   info={}
   for k2,a2,b2 in boxes(f,a,b):
    if k2==b'tkhd':
     f.seek(b2-8);w,h=struct.unpack('>II',f.read(8));info['size']=(w>>16,h>>16)
    if k2==b'mdia':
     for k3,a3,b3 in boxes(f,a2,b2):
      if k3==b'hdlr':f.seek(a3+8);info['handler']=f.read(4)
      if k3==b'mdhd':
       f.seek(a3);v=f.read(1)[0];f.seek(a3+(20 if v else 12))
       info['timescale'],info['duration']=struct.unpack('>IQ' if v else '>II',f.read(12 if v else 8))
      if k3==b'minf':
       for k4,a4,b4 in boxes(f,a3,b3):
        if k4!=b'stbl':continue
        for k5,a5,b5 in boxes(f,a4,b4):
         if k5==b'stsd':
          f.seek(a5+8+32);info['avc1']=struct.unpack('>HH',f.read(4))
         if k5==b'stsz':f.seek(a5+8);info['frames']=struct.unpack('>I',f.read(4))[0]
   if info.get('handler')==b'vide':
    return dict(avc1=info.get('avc1'),width=info['size'][0],height=info['size'][1],frames=info.get('frames'),seconds=round(info['duration']/info['timescale'],3))
 return dict(error='no video track')
from pathlib import Path
import av,json,hashlib
d=Path('E:/')
print([(f.name,hashlib.sha256(f.read_bytes()).hexdigest()) for f in d.glob('EG*.BIN')])
data=[]
for f in sorted(d.glob('DCIM/*/*.MOV')):
 if f.name<'DSC_0080.MOV':continue
 with av.open(str(f)) as m:
  s=m.streams.video[0]
  sizes=set()
  n=bad=0
  for fr in m.decode(video=0):
   n+=1
   bad+=int(fr.is_corrupt)
   sizes.add((fr.width,fr.height))
  assert len(sizes)==1 and n==s.frames and bad==0

  row=dict(name=f.name,checked_frames=n,**video(f),decoded=[fr.width,fr.height],fps=str(s.average_rate))
  print(row); data.append(row)
Path('report/card-clips.json').write_text(json.dumps(data,indent=1))
