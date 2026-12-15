import struct
def check(s,log,callback):
 import record_probe as rp
 from ptp_virtual_session import SEND_RESP,install_virtual_sender
 def w(a):return int.from_bytes(s.remote.memory(a,4),'little')
 def call(pc,*args):return rp.call_on(s,'02',pc,args,seconds=65)[0]
 def state():
  return {hex(a):hex(w(a)) for a in [0xd0395ec0,0xd0395ec4,0xd038eaec,0xc18fae0c,0xc18c0e1c,0xc18c0e20,0xc1816a40,0xc24dfb0c,0xc24e96fc]}
 print('cb',hex(callback),flush=True)
 assert callback&1 and 0x11e10000<callback<0x11e20000
 log['original']=state()
 log['selected']=call(callback,0,0,0,0)
 s.run_for(1.2)
 log['after_menu']=state()
 print(log['original'],log['after_menu'],flush=True)
 install_virtual_sender(s)
 area=call(rp.MALLOC,0x5400,0)
 sd=w(0xd0395ef4)
 assert 0xc0000000<area<0xdfff0000 and w(sd+0x1680)==0x314b5850
 a=area+0x5100
 rp.write(s,area,struct.pack('<7I',0x314b5850,0,0,sd+0x1680,0x31544d58,0,27))
 rp.write(s,sd+0x1684,struct.pack('<I',area))
 log['fixtures']=['USB application presence 0xc18ebdee=1','D1F0 0xc18eb675=1','virtual transport','debug allocation']
 rp.write(s,0xc18ebdee,bytes([1]))
 rp.write(s,0xc18eb675,bytes([1]))
 rp.write(s,a,struct.pack('<IHHI',12,1,0x920a,7))
 import json
 from pathlib import Path
 ready=json.loads((Path(__file__).resolve().parent/'../sd-menu-xl/report/og30-xl-one/capture.jsonl').read_text().splitlines()[1])
 fields={0xd0395ec0:'request',0xd0395ec4:'active',0xd038eaec:'map',0xc18fae0c:'sensor_word',0xd038eae0:'tall',0xd038eae4:'guard',0xc24dfb0c:'error'}
 for dest,key in fields.items():rp.write(s,dest,struct.pack('<I',ready[key]))
 rp.write(s,0xc24e96fc,struct.pack('<3I',2,4,0))
 log['fixtures']+=list(fields.values())+['OG30 property triple, no sensor model or buffer relocation']
 log['fixtures']+=['pre-existing recorder mode 2 (positive control only)']
 rp.write(s,0xc18c0e1e,bytes([2]))
 log['preflight']=state()
 log['prohibit']=call(0x1034fb54)
 log['commands']=[]
 for fn in (0x1034670e,0x10346762):
  v,o=rp.call_on(s,'02',fn,[0,a],seconds=70,observe=(SEND_RESP,),capture=lambda r,g:dict(answer=g['r1'],count=g['r2']))
  log['commands'].append(dict(fn=hex(fn),ret=v,trace=o))
  print('result',v,[(x['answer'],x['count']) for x in o],flush=True)
  if not v:break
 log['end']=state()
 log['ram']=[list(struct.unpack('<16I',s.remote.memory(area+0x4600+64*i,64))) for i in range(min(w(area+20),32))]
 print(log['ram'],flush=True)
