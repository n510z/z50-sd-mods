import struct,json
def run(s,log,fw):
 import z50_input as z,record_probe as rp
 img=fw.read_bytes()
 i=img.index(b'ID_SW1_PLAY\x00')
 mask=struct.unpack_from('<I',img,i+36)[0]
 assert mask==2
 info=log['key']=dict(table=hex(0x10020000+i),mask=mask,events=[])
 base=z._words(s,z.KEY_STORE,12)
 base[4]=base[5]=0
 assert not base[1]&mask
 for edge in (mask,0):
  frame=base.copy()
  frame[1]|=edge
  rp.write(s,z.KEY_STATE,struct.pack('<12I',*frame))
  rp.write(s,z.KEY_MESSAGE,struct.pack('<II',0,z.KEY_STATE))
  val,obs=rp.call_on(s,'02',z.FAMILY2,[z.KEY_MESSAGE],seconds=70,observe=(0x101acb5a,0x101acc96,0x10172e60),capture=lambda r,regs:{'pc':regs['r15'],'r0':regs['r0'],'r1':regs['r1']})
  got=z._words(s,z.KEY_STORE,12)
  info['events'].append(dict(edge=edge,store=got,copied=got==frame,trace=obs[:12]))
  print('Play',edge,got, str(obs[:3])[:450],flush=True)
  s.run_for(.35)
 info['after']=z._words(s,z.KEY_STORE,12)
 info['decoder_slots']=z._words(s,0xc1f7684c,3)
 info['metadata']=z._words(s,0xc1f6a898,3)
 print('result',info['metadata'],info['decoder_slots'],flush=True)

 from ptp_virtual_session import install_virtual_sender,SEND_RESP
 install_virtual_sender(s)
 a=rp.call_on(s,'02',rp.MALLOC,[512,0],seconds=55)[0]
 rp.write(s,a,struct.pack('<IHHI',12,1,0x920a,1))
 def obs(r,regs):return dict(r0=regs['r0'],r1=regs['r1'],r2=regs['r2'])
 log['ptp_no_usb']=ld=[]
 for fn in (0x1034670e,0x10346762):
  val,pts=rp.call_on(s,'02',fn,[0,a],seconds=55,observe=(0x10346728,0x10346778,SEND_RESP),capture=obs)
  ld.append(dict(pc=hex(fn),result=val,points=pts))
  print('920A',val,[(x['pc'],x['r0'],x['r1']) for x in pts],flush=True)
  if not val:break
