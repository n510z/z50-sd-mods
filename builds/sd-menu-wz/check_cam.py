import sys,struct,json,time
from pathlib import Path
sys.path.insert(0,str(Path('../../emulator/tools/z50_usb').resolve()))
from z50_ptp import WpdCamera
from z50_fetch_object import ptp_string
with WpdCamera() as c:
 d=c.device_info()
 print(d['model'],d['version'],[hex(k) for k in d['operations'] if k>=0x9000])
 print('props',[hex(k) for k in d['device_props'] if k in [0x5001,0xd1f0,0xd1a2,0xd1b3,0xd1ac,0xd1a0]])
 for p in (0x5001,0xd1f0,0xd1a2,0xd1b3,0xd1ac,0xd1a0):
  if p in d['device_props']:print(hex(p),c.read(0x1015,(p,)))
 data,resp=c.read(0x1007,(0xffffffff,0,0))
 if len(data)>=4:
  n,=struct.unpack_from('<I',data)
  print(n,'objects')
  for h in struct.unpack_from(f'<{n}I',data,4)[-16:]:
   f,r=c.read(0x1008,(h,))
   if len(f)>52:print(hex(h),ptp_string(f,52)[0],struct.unpack_from('<I',f,8)[0])
