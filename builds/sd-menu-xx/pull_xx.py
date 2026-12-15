from pathlib import Path
import sys,os
exec(Path('usb_xx.py').read_text().split('report={')[0])
out=D/'report/usb-xx-20261216-161118'
rows=json.loads((out/'report.json').read_text())['clips']
local=Path(os.environ['TEMP'])/'z50xx-161118'
local.mkdir(exist_ok=True)
print(local,flush=True)
with camera() as cam:
 c=lc.Cam(cam)
 assert cam.device_info()['model'].strip()=='Z 50' and read(cam,10)[0]==0 and c.prop(0x5001)>=30
 for r in rows:
  h,n=r['h'],r['n']
  info,rc=cam.read(0x1008,(h,))
  assert rc[0]==0x2001 and info[53:53+2*info[52]].decode('utf-16le').strip('\0')==r['name']
  assert r['name'].startswith('DSC_01') and len(r['name'])==12
  p=local/r['name']
  if p.exists() and p.stat().st_size==n:continue
  with p.open('wb') as f:
   while f.tell()<n:
    b,rc=cam.read(0x101b,(h,f.tell(),min(4*1024**2,n-f.tell())))
    assert rc[0]==0x2001 and b
    f.write(b)
  print(r['name'],p.stat().st_size,flush=True)
