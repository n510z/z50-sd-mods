"""Exercise the ARM player, relocated NKA and PTP callbacks. No physical camera."""
from test_menu_play import *
from test_xb import RAM,SP,STOP,UC_HOOK_CODE,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_R0
from test_library import VIDEO,SETUP
import binascii,io,sys
import av,numpy as np
from PIL import Image
LCD=0x20144000
SD=0xc3100000
DBG=0xc3110000
RX=0xc3120000
APP=0xc3130000
OSD=0xe9000000
TEMP=0xea000000
PANEL=0xe0000000
KEY=0xc25565e8
MAGIC=0x314b5850
report=dict(sha256=sha256(fw).hexdigest(),physical=False,usb_controller=False,scope='CPU emulation of player setup, input/UV hook, scaler setup, menu app and native USB callbacks. PyAV substitutes for codec and LCD scaling. RTOS, LCD register contents and USB transport are fixtures.')
def test_mount():
 m,mount=lab.prepare(False)
 for name in ['MOD06.Z50','PLAYDBG.NKA']:m.files['A:\\'+name]=(D/'out'/name).read_bytes()
 report['movie_menu']=list(mount(VIDEO))
 report['setup']=list(mount(SETUP))
 print('menus',report['movie_menu'],report['setup'],flush=True)
 assert 'PLAY DEBUG' in report['setup']
 del m.files['A:\\PLAYDBG.NKA']
 assert 'PLAY DEBUG' not in mount(SETUP)
def packet_bytes(values):return struct.pack('<%dI'%len(values),*values)
def load():
 global t,c,u,entry
 t=Test(fw);c=t.c;u=c.u
 for a,n in [(SD,0x40000),(LCD,0x3000),(KEY,0x1000),(0xc18ff000,4096),(TEMP,0x110000),(OSD,0x110000),(PANEL,0x100000),(DPB+0xe10000,0xe10000)]:
  if n>=0x40000:u.mem_map(a,n)
  else:c.map(a,n)
 c.word(0xc24df5f4,1)
 for off,v in [(0x2110,1),(0x2200,0x30006),(0x2204,0x01e002d0),(0x2440,OSD),(0x24c0,OSD+0xb0000),(0x2500,1440),(0x2540,720),(0x110,1),(0x200,0x300004),(0x204,0x01e002d0),(0x210,PANEL),(0x220,PANEL+720*480),(0x240,720),(0x250,720),(0x260,0)]:c.word(LCD+off,v)
 app=(D/'out/PLAYDBG.NKA').read_bytes()
 hdr='<IHHIIIIIIHH16s'
 magic,n,ver,size,bss,entry,at,count,stack,pri,crc,task=struct.unpack_from(hdr,app)
 image=bytearray(app[n:])
 assert binascii.crc_hqx(image,0)==crc and magic==0x31414b4e and size==len(image)
 for i in range(count):
  pos=struct.unpack_from('<I',image,at+4*i)[0]
  val=struct.unpack_from('<I',image,pos)[0]
  struct.pack_into('<I',image,pos,val+APP)
 c.write(APP,image);entry+=APP
 for a in [0x10172348,0x1017235a,0x10172fb4,0x10173018,0x101db010,0x10036094,0x1041998a,0x104198fc,0x10419810,0x10419824,0x1053d69e,0x1053d6a4]:
  u.hook_add(UC_HOOK_CODE,service,begin=a,end=a)
 assert c.call(0x11e1a4b8)==SD
 assert c.read_word(SD+0x1680)==MAGIC and not c.read_word(SD+0x1684)
 print('heap off',flush=True)
responses=[];sent=[];keys=[];freed=[];capacity=0x8000
def service(u,pc,n,_):
 a,b,d,e=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
 ret=0
 if pc==0x10172348:ret={0x16a0:SD,0x5000:DBG,1036800:TEMP}[a]
 elif pc==0x1017235a:freed.append(a)
 elif pc==0x10172fb4:c.write(a,u.mem_read(b,d));ret=a
 elif pc==0x10173018:c.write(a,bytes(b))
 elif pc==0x10036094:
  assert keys,'button timeout'
  c.word(KEY+4,keys.pop(0))
 elif pc==0x1041998a:
  assert (a,b,d)==(RAM+0x9000,0x2001,5)
  responses.append(list(struct.unpack('<5I',u.mem_read(e,20))))
 elif pc==0x104198fc:
  assert (a,b,d,e)==(RAM+0x9000,RX,0x4500,5000)
  sent.append(bytes(u.mem_read(b,d)));ret=1
 elif pc==0x10419810:ret=RX
 elif pc==0x10419824:ret=capacity
 elif pc in (0x1053d69e,0x1053d6a4):ret=77
 u.reg_write(UC_ARM_REG_R0,ret);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
def toggle(on):
 keys[:]=[0,1,1,0,0x8000]
 assert c.call(entry,(0x11e17aac,0,0),limit=5000000)==0
 assert not keys
 c.word(KEY+4,0)
 assert c.read_word(SD+0x1684)==(DBG if on else 0)
 print('NKA toggled',on,flush=True)
def request(which,rc=0x2001,marker=0xfeeb,expect_begin=True):
 a=RAM+0x9000
 block=struct.pack('<IHHI5I',32,1,0x94ff,0x61,marker,MAGIC,which,0,0)
 c.write(a,block)
 assert not responses and not sent
 start=c.call(c.read_word(0x11388028),(0,a,0,0))
 if marker!=0xfeeb:
  assert start==77 and not responses
  return
 if start==1:
  assert expect_begin
  assert c.call(c.read_word(0x1138802c),(0,a,0,0))==int(rc==0x2001)
 else: assert not expect_begin and start==0
 assert bytes(u.mem_read(a,32))==block
 response=responses.pop()
 assert response[0]==rc,(which,response)
 if rc==0x2001:
  data=sent.pop()
  assert len(data)==response[1]==0x4500
  assert response[2:]==[*struct.unpack_from('<2I',data,4),MAGIC]
  return data
 assert not sent
def nv(frame,w,h):
 v=frame.reformat(width=w,height=h,format='nv12')
 return b''.join(np.frombuffer(p,np.uint8).reshape(-1,p.line_size)[:n,:w].tobytes() for p,n in zip(v.planes,(h,h//2)))
def main():
 global capacity
 test_mount()
 load()
 request(0,0xa001,expect_begin=False);request(1,0xa001,expect_begin=False);request(0,marker=0x1234)
 mov=D.parent/'sd-menu-xf/report/play-20261215-235524/camera.mov'
 raw=mov.read_bytes();report['movie_sha256']=sha256(raw).hexdigest()
 at=raw.index(b'tkhd')-4
 wh=tkhd(t,raw[at:at+92].hex())
 assert wh==[3840,2560]
 info=report['decoder']=t.test(*wh)
 print('native player',info,flush=True)
 screen(t,*wh,info['lcd'][:2],slot=1)
 assert not c.read_word(SD+0x1684) and not c.read_word(DBG)
 toggle(True)
 request(0,0xa001);request(20,0x201d,expect_begin=False)
 c.word(0xc1816a40,1);request(1,0xa001,expect_begin=False);c.word(0xc1816a40,0)
 capacity=1024;request(1,0xa001);capacity=0x8000
 path=D/'report'; history=[]; unique=set()
 with av.open(str(mov)) as src:
  for i,fr in enumerate(src.decode(video=0),1):
   if i>12:break
   assert not fr.is_corrupt
   yuv=nv(fr,*wh)
   c.write(DPB+0xe10000,yuv)
   # Use the firmware-selected destination rectangle to model the display layer.
   w,h,x,y,_,_=info['lcd']
   dst=nv(fr,w,h)
   panel=np.full((720*0+720,720),128,np.uint8);panel[:480]=16
   panel[y:y+h,x:x+w]=np.frombuffer(dst[:w*h],np.uint8).reshape(h,w)
   panel[480+y//2:480+(y+h)//2,x:x+w]=np.frombuffer(dst[w*h:],np.uint8).reshape(h//2,w)
   c.write(PANEL,panel.tobytes())
   row=screen(t,*wh,(w,h),slot=1)
   if i==1:report['scaler']=row
   sample=request(0); live=request(1)
   seq,flags=struct.unpack_from('<II',sample,4)
   assert flags==7 and seq==(1 if i<4 else i//4*4),(seq,flags)
   assert struct.unpack_from('<I',live,8)[0]==14
   if i==seq:
    exp=np.frombuffer(yuv[:3840*2560],np.uint8).reshape(2560,3840)[20::40,20::40]
    assert sample[256:6400]==exp.tobytes()
    assert sample[9472:14872]==panel[4:480:8,4::8].tobytes()
    assert sample[9472:17572]==live[9472:17572]
    unique.add(sha256(sample[256:6400]).hexdigest())
    (path/f'frame-{i:02}.pkt').write_bytes(sample)
    (path/f'live-{i:02}.pkt').write_bytes(live)
   history.append([i,seq,flags])
 assert len(unique)==4
 assert request(0)==sample
 saved=c.read_word(SLOTS)
 c.word(SLOTS,0)
 c.word(DBG+4,15)
 c.call(0x11e16020,(SP+32,))
 c.word(SLOTS,saved)
 assert request(0)[256:]==bytes(0x4500-256)
 toggle(False)
 assert DBG in freed and not any(u.mem_read(DBG,0x5000))
 request(1,0xa001,expect_begin=False)
 report.update(passed=True,distinct=len(unique),sequence=history,off_rejected=True,free_after_off=True)
 (path/'play-pixels.json').write_text(json.dumps(report,indent=2))
 print('PASS',history)
if __name__=='__main__':main()
