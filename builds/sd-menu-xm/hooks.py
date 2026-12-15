# Every hook site is verified against the immutable XJ input. No PC-relative instructions copied.
ranges=[[0x11e14594,0x11e14620],[0x11e14868,0x11e148f8],[0x11e15e88,0x11e15f14],
 [0x11e16258,0x11e162fc],[0x11e17494,0x11e17500],[0x11e176ac,0x11e17700],
 [0x11e17720,0x11e17784],[0x11e17d40,0x11e17da0],[0x11e133b4,0x11e13400],
 [0x11e193f0,0x11e1942c],[0x11e14808,0x11e14840],[0x11e1595c+184,0x11e15a48],
 [0x11e17ea0+448,0x11e180a0],[0x11e16104+256,0x11e1623c]]
m['events']={}
def call(pc):return f'ldr.w ip,={pc|1};blx ip;'
def probe(site,expect,num,name,pre,post):
 size=len(bytes.fromhex(expect))
 end=site+size
 # Save arguments, caller LR and condition codes. All sites are at aligned stack depths.
 code=pre+f'''
 push.w {{r0,r1,r2,r3,ip,lr}}
 mrs r2,apsr
 push {{r2,r3}}
 movs r1,#{num}
 bl 0x11e1595c
 pop {{r2,r3}}
 msr apsr_nzcvq,r2
 pop.w {{r0,r1,r2,r3,ip,lr}}
 '''+post+f'\nldr.w pc,={end|1}\n'
 for region in sorted(ranges,key=lambda r:r[1]-r[0]):
  addr,limit=region
  bb=bytes(ks.asm(code,addr)[0])
  if addr+len(bb)<=limit:break
 else:raise RuntimeError((name,len(bb),ranges))
 put(addr,bb,name)
 region[0]+=len(bb)+(-len(bb)%4)
 stub=b'\x00\xbf'*(int(site%4==2))+bytes.fromhex('dff800f0')+struct.pack('<I',addr|1)
 assert len(stub)<=size
 put(site,stub+b'\x00\xbf'*((size-len(stub))//2),name+' entry',expect)
 m['events'][num]=dict(site=hex(site),name=name,stub=hex(addr),resume=hex(end))
probe(0x10346724,'e5f7acfd40b14af20401',1,'prohibit',call(0x1032c280),'cbnz r0,denied; ldr.w pc,=0x1034673d; denied: movw r1,#0xa004')
probe(0x1034676c,'fff7e2fc23480068',2,'application_wait',call(0x10346134),'ldr r0,=0xc18e9d70;ldr r0,[r0]')
probe(0x10346774,'b0f6defc42f20104',3,'start_result',call(0x101f7134),'movw r4,#0x2001')
probe(0x101f7154,'0420fef78ffe0400',4,'submit_result','movs r0,#4;'+call(0x101f5e78),'movs r4,r0')
probe(0x101f716c,'7cf72df807465b48',5,'wait_result',call(0x101731ca),'mov r7,r0;ldr r0,=0xc23877a4')
probe(0x101f7134,'2de9f041054601f070f8',6,'rec_busy','push.w {r4,r5,r6,r7,r8,lr};mov r5,r0;'+call(0x101f821e),'')
probe(0x1026cc36,'994840f20041383806f70ff9',7,'gate_reject','mov r0,r5;','ldr r0,=0xc1f76ec0;movw r1,#0x400;subs r0,#0x38;'+call(0x10172e60))
probe(0x10292d32,'10b50c46014687481422',8,'encoder_submit','','push {r4,lr};mov r4,r1;mov r1,r0;ldr r0,=0xc1d771e8;movs r2,#0x14')
probe(0x10277d18,'2de9f043df4885b0',9,'mux_setup','','push.w {r4,r5,r6,r7,r8,r9,lr};ldr r0,=0xc1816a4c;sub sp,#0x14')
probe(0x1026e104,'70b59cb004467021',10,'request','','push {r4,r5,r6,lr};sub sp,#0x70;mov r4,r0;movs r1,#0x70')
probe(0x10276bec,'f0b589b00c460026',11,'encoder_config','','push {r4,r5,r6,r7,lr};sub sp,#0x24;mov r4,r1;movs r6,#0')
probe(0x1026cb6e,'f8b50026012035460096',12,'gate_enter','','push {r3,r4,r5,r6,r7,lr};movs r6,#0;movs r0,#1;mov r5,r6;str r6,[sp]')
probe(0x10255b2c,'2de9f04f97b04ff0000b',13,'build_request','','push.w {r4,r5,r6,r7,r8,r9,r10,r11,lr};sub sp,#0x5c;mov.w r11,#0')
probe(0x1026cfc0,'10b50af058f96420',14,'control_start','push {r4,lr};'+call(0x10277276),'movs r0,#0x64')
