import sys,struct,json
from pathlib import Path
sys.path.insert(0,str(Path('../../emulator/tools/z50_usb').resolve()))
from z50_ptp import WpdCamera
from z50_fetch_object import ptp_string
old=json.loads(Path('../sd-menu-wy/report/on-card-formats.json').read_text())
with WpdCamera() as c:
 info=c.device_info()
 log={'device':info['model'],'version':info['version'],'operations':list(map(hex,info['operations'])),'objects':{}}
 data,r=c.read(0x1007,(0xffffffff,0,0))
 assert r[0]==0x2001
 for h in struct.unpack_from('<%dI'%struct.unpack_from('<I',data)[0],data,4):
  f,r=c.read(0x1008,(h,))
  if len(f)<54:continue
  name=ptp_string(f,52)[0]
  if not name.endswith('.MOV'):continue
  entry={'ptp_size':struct.unpack_from('<II',f,26),'length':struct.unpack_from('<I',f,8)[0]}
  if name in old:entry['prior_card_header']=old[name]
  log['objects'][name]=entry
 print(list(log['objects'].items())[-3:])
 Path('report/objects.json').write_text(json.dumps(log,indent=2))
