from pathlib import Path
import av,os
root=Path(os.environ['TEMP'])/'z50xx-161118'
for p in sorted(root.glob('*.MOV')):
 with av.open(str(p)) as v:
  s=v.streams.video[0]
  f=next(v.decode(video=0))
  print(p.name,s.width,s.height,s.sample_aspect_ratio,s.display_aspect_ratio,f.sample_aspect_ratio if hasattr(f,'sample_aspect_ratio') else '-',s.average_rate)
  f.reformat(width=640,height=round(640*s.height/s.width),format='rgb24').to_image().save(str(root/(p.stem+'.png')))
