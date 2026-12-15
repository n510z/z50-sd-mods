from pathlib import Path
import struct,hashlib
def check(s,log):
 import record_probe as rp
 from ptp_virtual_session import install_virtual_sender,capture_response,SEND_RESP
 r=s.remote
 def word(a):return int.from_bytes(r.memory(a,4),'little')
 def call(a,*args):return rp.call_on(s,'02',a&~1,list(args),seconds=75)[0]
 state=word(0xd0395ef4)
 assert word(state+0x1680)==0x314b5850 and word(state+0x1684)==0
 log['default_off']=True
 tmp=call(rp.MALLOC,0x2000,0)
 assert 0xc0000000<=tmp<0xe0000000
 # Drive native track parser and resolution getters with the original movie header.
 mov=Path(__file__).resolve().parent/'../sd-menu-xf/report/play-20261215-235524/camera.mov'
 data=mov.read_bytes()
 offset=data.index(b'tkhd')-4
 hdr=data[offset:offset+92]
 rp.write(s,tmp+0x1000,hdr)
 assert call(0x102cf8c4,tmp,tmp+0x1000)==0
 for k,fn in enumerate((0x102cf4a4,0x102cf3d4)):assert call(fn,tmp,tmp+0x1200+k*4)==0
 wh=[word(tmp+0x1200+i*4) for i in range(2)]
 log['native_header']=dict(size=wh,decoder_class=call(0x104f232a,*wh),movie=hashlib.sha256(data).hexdigest(),mode='explicit ARM calls, not a Play button event')
 print('QEMU movie',log['native_header'],flush=True)
 assert wh==[3840,2560]
 log['bridge']=dict(usb_controller=False,transport='S110 virtual SEND_RESP',stub=install_virtual_sender(s),commands=[])
 for op,params,slot,want in [(0x94fd,[0xfeed,14,0x3141585a,0,0],0x11387ff0,0x2001),(0x94ff,[0xfeeb,0x314b5850,1,0,0],0x11388028,0xa001)]:
  a=tmp+0x1500
  rp.write(s,a,struct.pack('<IHHI5I',32,1,op,111,*params))
  fn=word(slot)&~1
  code,obs=rp.call_on(s,'02',fn,[0,a,0,0],observe=(SEND_RESP,),capture=capture_response,seconds=70)
  hit=next(o for o in obs if o.get('pc')==hex(SEND_RESP))
  log['bridge']['commands'].append(dict(op=hex(op),params=params,result=hit['params'],ret=code))
  print('PTP',log['bridge']['commands'][-1],flush=True)
  assert int(hit['params'][0],16)==want
 # Only this disposable QEMU instance. Supply transport buffer and completion stubs.
 # Feed the output of the relocated NKA/Unicorn test into the same XL data phase.
 from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
 ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
 area=call(rp.MALLOC,0x9800,0)
 assert 0xc0000000<=area<0xdfff6000
 rx=area+0x5000
 def inject(pc,asm):
  bb=bytes(ks.asm(asm,pc)[0]);rp.write(s,pc,bb);assert r.memory(pc,len(bb))==bb
 inject(0x10419810,f'ldr r0,={rx}; bx lr')
 inject(0x10419824,'mov.w r0,#0x4500; bx lr')
 inject(0x104198fc,'movs r0,#1; bx lr')
 bridge=log['bridge']
 bridge['data_fixtures']='PTP RX buffer API, send data / response completion, ON state and playback payload from ARM test. Firmware controls dispatch and copies.'
 bridge['frames']=[]
 for num in [4,12]:
  folder=Path(__file__).resolve().parent/'report'
  packet=(folder/f'frame-{num:02}.pkt').read_bytes()
  dest=area+128
  for off in range(0,len(packet),512):rp.write(s,dest+off,packet[off:off+512])
  rp.write(s,area,struct.pack('<4I',0x314b5850,num,0x4b584746,state+0x1680))
  rp.write(s,state+0x1684,struct.pack('<I',area))
  rp.write(s,a,struct.pack('<IHHI5I',32,1,0x94ff,112+num,0xfeeb,0x314b5850,0,0,0))
  assert call(word(0x11388028),0,a,0,0)==1
  code,obs=rp.call_on(s,'02',word(0x1138802c)&~1,[0,a,0,0],observe=(SEND_RESP,),capture=capture_response,seconds=75)
  hit=next(o for o in obs if o.get('pc')==hex(SEND_RESP))
  received=b''.join(r.memory(rx+i,min(512,len(packet)-i)) for i in range(0,len(packet),512))
  assert code==1 and [int(x,16) for x in hit['params']]==[0x2001,0x4500,num,7,0x314b5850] and received==packet
  (folder/f'qemu-play-{num}.pkt').write_bytes(received)
  bridge['frames'].append(dict(seq=num,bytes=len(received),hash=hashlib.sha256(received).hexdigest(),params=hit['params']))
  print('QEMU data',bridge['frames'][-1],flush=True)
 rp.write(s,area+16,struct.pack('<3I',0x31544d58,0,0))
 import z50_input as z
 bridge['xm']=[]
 def xm(cmd,idx):
  rp.write(s,a,struct.pack('<IHHI5I',32,1,0x94ff,433+cmd,0xfeeb,0x314b5850,cmd,idx,0x31544d58))
  assert call(word(0x11388028),0,a,0,0)==1
  def cap(r,g):
   if int(g['r15'],16)==SEND_RESP:return capture_response(r,g)
   return dict(key=hex(word(z.KEY_STORE+4)),r0=g['r0'])
  code,obs=rp.call_on(s,'02',word(0x1138802c)&~1,[0,a,0,0],observe=(SEND_RESP,0x101acb5a,0x101acc96,0x10214634,0x1021472a),capture=cap,seconds=65)
  hdr=list(struct.unpack('<11I',r.memory(rx,44)))
  row=dict(cmd=cmd,idx=idx,header=hdr,obs=[{k:v for k,v in o.items() if k!='registers'} for o in obs])
  bridge['xm'].append(row)
  print('XM',row,flush=True)
  assert code==1 and hdr[0]==0x31544d58 and hdr[2]==cmd
  return hdr
 assert xm(8,234)[9]==234
 assert xm(7,5)[4]==3
 s.run_for(.5)
 bridge['after_play']=dict(keys=z.state(s),decoder=word(0xc1f7684c),geometry=[word(0xc1f6a89c),word(0xc1f6a8a0)])
 if z.touch_ready(s)==(True,(720,480)):assert xm(9,360+(240<<16))[4]==3
 # Virtual PTP. Observe the preflight with the boot state, then model AppMode in a disposable guest.
 bridge['start_checks']=[]
 for app in (0,1):
  if app:rp.write(s,0xc18ebdee,b'\x01')
  rp.write(s,a,struct.pack('<IHHI',12,1,0x920a,57))
  v,o=rp.call_on(s,'02',0x1034670e,[0,a],observe=(SEND_RESP,0x10346728,0x10346724),capture=lambda r,g:dict(r0=g['r0'],r1=g['r1']),seconds=60)
  bridge['start_checks'].append(dict(app_fixture=app,prohibit=hex(call(0x1034fb54)),allowed=v,obs=o))
  print('REC check',app,v,[x['r1'] for x in o],flush=True)
 hdr=xm(2,0)
 bridge['ram_events']=[list(struct.unpack('<16I',r.memory(rx+128+64*i,64))) for i in range(min(hdr[1],32))]
 rp.write(s,state+0x1684,bytes(4))
 bridge['passed']=True
