# After the camera test: read the MOV headers of new clips on the card (read-only) and judge each Open Gate clip.
#   py -3.12 -B check_r.py [E:/] [--after DSC_0076.MOV]
# Pass = video track 3216x2160, 3840x2560 or 4096x2304 and longer than 60 s. 1920x1080 after an OG selection = the XQ bug.
import sys,struct,json,datetime
from pathlib import Path
D=Path(__file__).resolve().parent
args=[a for a in sys.argv[1:] if not a.startswith('--')]
card=Path(args[0] if args else 'E:/')
after=sys.argv[sys.argv.index('--after')+1].upper() if '--after' in sys.argv else 'DSC_0076.MOV'
OG={(3216,2160):'OG 3216x2160 30p',(3840,2560):'OG 3840x2560 25p',(4096,2304):'WIDE 4096x2304 25p'}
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
         if k5==b'stsz':f.seek(a5+8);info['frames']=struct.unpack('>I',f.read(4))[0]
   if info.get('handler')==b'vide':
    return dict(width=info['size'][0],height=info['size'][1],frames=info.get('frames'),seconds=round(info['duration']/info['timescale'],3))
 return dict(error='no video track')
rows=[]
for p in sorted(card.glob('DCIM/*/*.MOV')):
 if p.name.upper()<=after:continue
 r=dict(name=p.name,bytes=p.stat().st_size,**video(p))
 key=(r.get('width'),r.get('height'))
 r['profile']=OG.get(key,'not Open Gate' if 'width' in r else '?')
 r['verdict']=('PASS' if key in OG and r['seconds']>60 else 'SHORT' if key in OG else 'FAIL' if 'width' in r else 'BROKEN')
 rows.append(r);print(r)
out=D/'report'/datetime.datetime.now().strftime('camera-%Y%m%d-%H%M%S.json')
out.write_text(json.dumps(dict(card=str(card),after=after,clips=rows,physical=True),indent=2))
print(out)
