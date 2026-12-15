"""Execute XJ handlers and region table transitions. No connected device.
The service boundary is explicit: native menu requests are replayed as
layout 2/3 transitions. No timing, DMA or real sensor frames are simulated."""
from test_menu_play import D,Test,lab,FRAME,json,struct,fw,sha256
from test_xb import RAM,SP,Context
from unicorn.arm_const import *
from unicorn import UC_HOOK_CODE
B=0x10020000
def unpack(img,a,n):return struct.unpack_from('<%dI'%n,img,a-B)
meta=json.loads((D/'out/EG1630XJ.json').read_bytes())
wv=(D.parent/'sd-menu-wv/out/EG1630WV.BIN').read_bytes()
xf=(D.parent/'sd-menu-xf/out/EG1630XF.BIN').read_bytes()
assert sha256(wv).hexdigest()==meta['wv'] and sha256(fw).hexdigest()==meta['sha256']
T=0x1136a118
TW=int(meta['table'],16)
TAB=[0x11369cbc,0x11369e30,0x11369fa4,T]
BASES,LAY,FLAG,PM=0xc261edbc,0xc261ef00,0xc18db680,0xc1f1dbe4
COOKIE,TAG=0xd038eaec,0x33475657
REQ,ACT,OG25,WIDE,GUARD=0xd0395ec0,0xd0395ec4,0xd038eae0,0xd038eae8,0xd038eae4
MAGIC=0x3154474f
def records(img,a):
 return {i:unpack(img,p,6) for i,p in enumerate(unpack(img,a,81)) if p}
assert records(fw,TW)==records(wv,T)
assert records(fw,T)==records(xf,T)
assert all(records(fw,p)==records(wv,p) for p in TAB[:3])
for a,n in [(0x11e16714,90),(0x11e15778,192),(0x106459cc,56),(0x1136941c,320)]:
 assert fw[a-B:a-B+n]==wv[a-B:a-B+n],hex(a)
report=dict(sha256=meta['sha256'],physical=False,steps=[],services='size notifications replayed, release and allocation backend, timers and locks simulated')
t=Test.__new__(Test)
t.c=c=Context(fw)
u=c.u
def reg(r):return u.reg_read(r)
def setr(r,v):u.reg_write(r,v)
for a,n in [(LAY-0x200,0x1000),(0xc18db000,0x1000),(0xc24df000,0x1000),(PM,104*81),(0xd0395000,4096),(0xd038c000,0x3000),(0xc18fa000,4096),(0xc18c0000,0x1000),(0xc1816000,0x1000),(0xc233f000,4096),(0xc180a000,4096),(0xc1890000,4096),(0xc24e9000,4096)]:c.map(a,n)
c.word(0xc24df5f4,1)
r0,r1,r2,r3,r4,r5,r6,r7,r8=[UC_ARM_REG_R0+i for i in range(9)]
def direct():
 for i in range(4):
  c.word(RAM,i)
  setr(r5,RAM)
  t.run(0x1012179e,0x101217c0)
  assert reg(r7)==TAB[i],('cold',i,hex(reg(r7)))
  for flag in [0,TAG]:
   c.word(COOKIE,flag)
   tab=TW if i==3 and flag else TAB[i]
   setr(r5,RAM)
   t.run(0x10122350,0x1012236e)
   assert reg(r7)==tab,('defer',i,hex(reg(r7)))
   t.run(0x10121818,0x10121836,1,0,i,1234)
   assert reg(r2)==tab and reg(r3)==1234,('overlap',i,hex(reg(r2)))
 for lo,expect in [(0xb0364000,0x1136a0e8),(0xf236ac00,int(meta['records'],16))]:
  c.word(BASES+27*4,lo)
  t.run(0x101264ec,0x10126502,3)
  assert reg(r0)==expect
 c.word(BASES+27*4,0)
 for val in [0,1,2,3,4]:
  c.word(RAM,val)
  c.word(LAY,2)
  c.word(REQ,MAGIC)
  setr(r6,RAM)
  t.run(0x10121e48,0x10121e66)
  assert reg(r7)==([*TAB[:3],TW,TAB[0]][val]),(val,hex(reg(r7)))
 for a in [BASES+108,BASES+180,BASES+184,FLAG,OG25,WIDE,GUARD,LAY,REQ,0xc24df5f4]:
  c.word(RAM,3)
  saved=c.read_word(a)
  c.word(a,0x52353247 if a==GUARD else 12345)
  setr(r6,RAM)
  t.run(0x10121e48,0x10121e66)
  assert reg(r7)==T and c.read_word(COOKIE)==0,hex(a)
  c.word(a,saved)
 c.word(REQ,0)
 print('selectors and blocked transitions passed',flush=True)
direct()
# Keep the actual 0x10121d4a switch loop. Model region back-end and unrelated services only.
regions={}
busy=set()
ring=[]
def service(u,pc,n,_):
 a,i=reg(r0),reg(r1)
 if pc==0x100e4c88:
  row=struct.unpack('<6I',u.mem_read(a,24))
  assert c.read_word(BASES+i*4)==row[4]
  regions[i]=row
  for off,v in [(4,row[4]),(8,row[1]),(12,row[2])]:c.word(PM+104*i+off,v)
 elif pc==0x100e4d3a:regions.pop(a,None)
 elif pc==0x100e4fb8:ring.append(struct.unpack('<4I',u.mem_read(a,16)))
 setr(r0,int(not (pc==0x100e4ee2 and a in busy)))
 setr(UC_ARM_REG_PC,reg(UC_ARM_REG_LR))
for a in (0x10172f44,0x10172f3e,0x10121c2c,0x10121bc0,0x10121b54,0x10121ae8,0x101216c6,0x10121608,0x10121548,0x101211d4,0x101210ec,0x100e4ee2,0x100e4d3a,0x100e4c88,0x100e4f1e,0x100e4fb8):
 u.hook_add(UC_HOOK_CODE,service,begin=a,end=a)
for k in range(81):
 if any(unpack(fw,tab+4*k,1)[0] for tab in TAB):c.word(0xc18db868+16*k,1)
c.word(LAY,0)
def switch(i,expected):
 c.write(RAM,struct.pack('<III',i,0,0))
 assert c.call(0x10121d4a,(RAM,))==1
 assert c.read_word(LAY)==i
 assert c.read_word(FLAG)==0
 assert regions==records(fw,expected),(i,list(regions),[k for k,v in regions.items() if v!=records(fw,expected).get(k)])
switch(2,TAB[2])
switch(3,T)
print('native layout manager passed',flush=True)
def getring(request):
 c.word(RAM+0x100,2)
 ring.clear()
 assert c.call(0x101272aa,(RAM+0x100,request))==1
 assert len(ring)==1
 start,n,slot,count=ring[0]
 assert start==c.read_word(BASES+180) and slot*count==n<=regions[45][1]
 return count
def status(page):
 setr(r5,page)
 t.run(0x11e1f4e8,0x11e1f4f2)
 return list(struct.unpack('<4I',u.mem_read(SP+0x28,16)))
def classify(w,h):
 c.write(RAM+10,struct.pack('<HH',w,h))
 setr(r5,RAM)
 t.run(0x100b2e3a,0x100b2ed2)
 a=reg(r6)
 c.word(0xc1890928,0)
 t.run(0x100b2f40,0x100b2f6e,RAM,0)
 return [a,c.read_word(0xc1890928)]
assert classify(3216,2160)==[1,1]
assert classify(3840,2560)==[2,2]
assert classify(3840,2160)==[2,2]
m,mount=lab.prepare(False)
m.files['A:\\MOD01.Z50']=(D/'out/MOD01.Z50').read_bytes()
m.files['A:\\OG30.LAB']=(D/'out/OG30.LAB').read_bytes()
assert m.word(0x11e14478)==unpack(fw,0x11e14478,1)[0]
menu=list(mount(FRAME).items())
lab.og(m,{})
for index in [1,1,0,1,2,1,0]:
 name,fn=menu[index]
 m.word(ACT,c.read_word(ACT))
 pos=len(m.sets)
 m.call(fn)
 steps=m.sets[pos:]
 assert steps==[(1,4 if index==1 else 5,0),(2,4 if index==1 else 5,0)],(name,steps)
 for a in (REQ,OG25,WIDE):
  c.word(a,m.word(a))
 assert c.read_word(REQ)==MAGIC
 switch(2,TAB[2])
 if len(report["steps"])==0:c.word(GUARD,0x55555555)
 # Execute the actual ch8 latch, starting at the original Thumb wrapper.
 c.word(0xc18fae0c,6)
 t.run(0x11e16714,0x11e15778)
 assert c.read_word(ACT)==MAGIC
 c.word(0xc18fae0c,5)
 c.write(0xc24e96fc,struct.pack('<III',*steps[-1]))
 switch(3,TW if index==1 else T)
 assert c.read_word(COOKIE)==(TAG if index==1 else 0)
 if index==1:
  for cap,text in [(0x25464000,b'OG30 RETRY '),(0x2e97d000,b'XJ 2160 30P')]:
   c.word(PM+104*45+8,cap)
   setr(r6,30)
   t.run(0x11e18d60,0x11e1fa36)
   assert bytes(u.mem_read(reg(r8),11))==text
  assert c.call(0x11e1f98c)==30
  assert getring(60)==60 and getring(12)==12
  for a in [PM+104*45+4,PM+104*45+8,BASES+108,BASES+180,BASES+184,COOKIE]:
   saved=c.read_word(a)
   c.word(a,saved-1)
   assert getring(60)==48,hex(a)
   c.word(a,saved)
  c.word(OG25,0x3532474f)
  c.word(0xc24e9700,5)
  assert not c.call(0x11e1bb98)
  c.word(0xc24e9700,4)
  c.word(OG25,0)
 else:
  assert c.call(0x11e1bb98)==1
  c.word(GUARD,0x52353247)
 n=getring(60)
 assert n==[40,60,36][index],n
 pages=[status(i) for i in range(8,12)]
 for page,addrs in zip(pages,[(REQ,ACT,OG25,COOKIE),(BASES+108,BASES+180,BASES+184,PM+104*45+8),(0xc1816a40,0xc24dfb0c,0xc18c0650,0xc233f2e8),(0xc180a808,0xc180a80c,0xc18fae0c,GUARD)]):
  assert page==[c.read_word(a) for a in addrs],(page,addrs)
 report['steps'].append(dict(mode=name,requests=steps,slots=n,usb=pages,base=[hex(regions[k][4]) for k in [27,45,46]]))
 print(name,steps,n,flush=True)
 c.word(GUARD,0)
report['passed']=True
(D/'report/switch.json').write_text(json.dumps(report,indent=2))
