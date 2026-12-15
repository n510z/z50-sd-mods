import sys,struct,time,json
from pathlib import Path
sys.path.insert(0,str(Path('../../emulator/tools/z50_usb').resolve()))
from z50_ptp import WpdCamera
from z50_fetch_object import ptp_string
from s143_still import handles
out=Path('report')
log={}
def note(k,v):
 log[k]=v;print(k,v,flush=True);(out/'physical.json').write_text(json.dumps(log,indent=2))
def prop(k):
 b,r=c.read(0x1015,(k,))
 assert r[0]==0x2001 and b
 return int.from_bytes(b,'little')
def snap(k):
 data,r=c.read(0x9203)
 off=data.find(b'\xff\xd8\xff')
 note(k,[hex(r[0]),off,len(data)])
 if off>=0:(out/(k+'.jpg')).write_bytes(data[off:])
def ok(k,r):
 note(k,hex(r[0]));assert r[0]==0x2001
with WpdCamera() as c:
 info=c.device_info()
 note('model',[info['model'],info['version']])
 assert info['model']=='Z 50' and info['version']=='V2.60'
 b=handles(c)
 props=[prop(k) for k in (0xd1f0,0xd1a2,0xd1a6,0xd0a0,0xd0a7,0x5001)]
 note('before',props)
 assert props[:5]==[0,0,1,1,0] and props[5]>=25
 assert int.from_bytes(c.read(0x1005,(0x10001,))[0][14:22],'little')>200000000
 ok('app',c.write(0x1016,(0xd1f0,),b'\x01'))
 try:
  ok('lv',c.send(0x9201))
  try:
   time.sleep(1.3);snap('before-rec')
   ok('rec',c.send(0x920a))
   try:
    time.sleep(1.1);snap('during-rec');time.sleep(.9)
   finally:ok('stop',c.send(0x920b))
   time.sleep(2);snap('after-rec')
  finally:ok('end',c.send(0x9202))
 finally:
  time.sleep(.7);ok('restore',c.write(0x1016,(0xd1f0,),b'\x00'))
  note('restored',[prop(k) for k in (0xd1f0,0xd1a2,0xd1a6,0xd0a0,0xd0a7)])
 time.sleep(1)
 for h in handles(c)-b:
  f,r=c.read(0x1008,(h,))
  name=ptp_string(f,52)[0];n=struct.unpack_from('<I',f,8)[0]
  note('new',[name,n,hex(h)])
  assert name.endswith('.MOV') and n<150000000
  with (out/'test.mov').open('xb') as file:
   while file.tell()<n:
    chunk,r=c.read(0x101b,(h,file.tell(),min(4194304,n-file.tell())))
    assert r[0]==0x2001 and chunk
    file.write(chunk)
