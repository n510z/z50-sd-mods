from layout import *
import struct,sys
sys.path.insert(0,str(D.parents[1]/'emulator/emulator'))
from test_apps_s142 import Camera
from test_apps_s140 import API_ORDER,API
from unicorn import *
from unicorn.arm_const import *
assert __debug__
root=sd if '--sd' in sys.argv else kit
fw=sd/firmware.name if root==sd else firmware
assert sha(fw)==build['sha']
rom=fw.read_bytes()
def block(a,n):return rom[a-0x10020000:a-0x10020000+n]
def ptr(a):return int.from_bytes(block(a,4),'little')
def inject(u):
 u.mem_map(0x11e12000,0x1000)
 u.mem_write(0x11e12000,block(0x11e12000,4096))
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
inject(u)
u.mem_map(0x102e3000,4096)
u.mem_map(0x60000000,65536)
f=0x60000100
p=f+128
def cstr(u,p):return bytes(u.mem_read(p,64)).split(b'\0')[0].decode()
def hook(u,addr,size,ctx):
 assert addr==expected_call
 assert u.reg_read(UC_ARM_REG_R0)==f
 if addr==0x102e3646:assert [u.reg_read(UC_ARM_REG_R1+i) for i in range(2)]==[mode,67]
 seen.append(cstr(u,int.from_bytes(u.mem_read(f,4),'little')))
 u.reg_write(UC_ARM_REG_R0,status)
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for a in (0x102e3646,0x102e36d2):u.hook_add(UC_HOOK_CODE,hook,begin=a,end=a)
spec=json.loads((D/'report/layout.json').read_text())
paths={n:v['dest'].replace('/','\\') for n,v in spec.items() if not n.endswith('.HTM')}
paths.update({'NES\\SCROLL.NES':'MODS\\NES\\SCROLL.NES','NESLOG.TXT':'MODS\\LOGS\\NESLOG.TXT','GAME.SAV':'MODS\\NES\\GAME.SAV','XM000000.LOG':'MODS\\LOGS\\XM000000.LOG','NES.CFG':'MODS\\CONFIG\\NES.CFG'})
for s in ('DCIM\\PHOTO.JPG','NIKON001.DSC','MODS\\LUTS\\CINE.NKC','NIKON\\X.CFG','XPVIEW\\LIST.XPI','EG1630XX.BIN','LONGNAME9.Z50'):paths[s]=s
count=0
for n,want in paths.items():
 for off,expected_call in [(0x11e179a0,0x102e3646),(0x11e179b8,0x102e36d2),(0x11e17ae8,0x102e3646),(0x11e17af4,0x102e36d2)]:
  for mode,status in [(0,0x04390080),(0x301,0x0439008c)]:
   seen=[]
   original=struct.pack('<I',p)+b'\xab'*84
   raw=('A:\\'+n).encode()+b'\0'+b'\xc1'*12
   u.mem_write(f,original)
   u.mem_write(p,raw)
   for i,r in enumerate([f,mode,67]):u.reg_write(UC_ARM_REG_R0+i,r)
   u.reg_write(UC_ARM_REG_SP,0x6000e000)
   u.reg_write(UC_ARM_REG_LR,0x6000f001)
   u.emu_start(ptr(off),0x6000f000,count=4096)
   assert seen==['A:\\'+want],(n,want,seen)
   assert u.reg_read(UC_ARM_REG_PC)==0x6000f000 and u.reg_read(UC_ARM_REG_SP)==0x6000e000
   assert u.reg_read(UC_ARM_REG_R0)==status and u.mem_read(f,len(original))==original and u.mem_read(p,len(raw))==raw
   count+=1
print('path checks',count)
card={'A:\\'+str(s.relative_to(root)):s.read_bytes() for s in (root/'MODS').rglob('*') if s.is_file()}
access=[]
class ModCamera(Camera):
 def service(self,u,a,size,name):
  if name in ('list','open','close'):
   at=u.reg_read(UC_ARM_REG_R0)
   access.append([name,cstr(u,at if name=='list' else self.word(at))])
  super().service(u,a,size,name)
lines=[]
def keys(m,n):
 if n==3:
  lines.extend(m.text(i) for i in range(4))
  print(lines,access)
 if n in (4,6,38,40,44,46,48,50):m.keys(*{4:['ok'],38:['menu'],44:['up'],48:['ok']}.get(n,[]))
 if n==43 or n==47:print(m.text(0),m.text(10))
 if n>115:raise Exception((access,[m.text(i) for i in range(14)]))
m=ModCamera(card['A:\\MODS\\APPS\\DENDY.NKA'],card,on_wait=keys,state=1)
inject(m.u)
for name,off in [('open',0x11e17ae8),('close',0x11e17af4)]:m.word(API+8+4*API_ORDER.index(name),ptr(off))
try:frames=m.run()
finally:print(access,list(m.written))
assert frames>0 and 'SCROLL.NES' in ' '.join(lines) and not m.position
assert ['open','A:\\MODS\\NES\\SCROLL.NES'] in access and ['list','A:\\MODS\\NES\\'] in access
assert set(m.written)=={'A:\\MODS\\CONFIG\\NES.CFG','A:\\MODS\\LOGS\\NESLOG.TXT'}
log=dict(sha=sha(fw),checks=count,access=access,frames=frames,writes=list(m.written),lines=lines)
(D/'report'/('sd-paths.json' if root==sd else 'paths.json')).write_text(json.dumps(log,indent=2))
print('ok',frames)
