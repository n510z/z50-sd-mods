from pathlib import Path
import av,json,hashlib
d=Path('E:/')
print(hashlib.sha256((d/'EG1630XU.BIN').read_bytes()).hexdigest())
data=[]
for f in sorted(d.glob('DCIM/*/*.MOV')):
 if f.name<'DSC_0080.MOV':continue
 with av.open(str(f)) as m:
  s=m.streams.video[0]
  row=[f.name,s.width,s.height,str(s.average_rate),s.frames,float(s.duration*s.time_base)]
  print(row); data.append(row)
Path('report/card-clips.json').write_text(json.dumps(data,indent=1))
