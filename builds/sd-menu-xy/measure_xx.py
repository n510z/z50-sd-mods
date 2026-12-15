import numpy as np,av,json,os
from pathlib import Path
root=Path(os.environ['TEMP'])/'z50xx-161118'
src=Path('../sd-menu-xx/report/usb-xx-20261216-161118/report.json')
info=json.loads(src.read_text())
a={}
for r in info['clips']:
 p=root/r['name']
 assert p.stat().st_size==r['n']
 with av.open(str(p)) as v:
  s=v.streams.video[0]
  assert [s.cctx.width,s.cctx.height]==r['avc1']
  f=next(v.decode(video=0))
  a[p.stem]=f.to_ndarray(format='gray').astype('f4')
  r['sar']=str(s.sample_aspect_ratio)
  r['fps']=str(s.average_rate)
x,y=a['DSC_0105'],a['DSC_0106']
def diff(x,y):
 return {k:round(float(v),4) for k,v in [('mae',np.mean(np.abs(x-y))),('correlation',np.mean((x-x.mean())*(y-y.mean()))/x.std()/y.std())]}
n=len(y)
yy=(np.arange(n)-(n-1)*0.5)*2244/2656+(n-1)*0.5
stats=info['first_frames_105_vs_106']={'direct':diff(x,y),'expected_center_crop':diff(x,y[yy.round().astype(int)]),'width':4096,'height':2304}
print(stats)
Path('report/physical-XX.json').write_text(json.dumps(info,indent=1))
