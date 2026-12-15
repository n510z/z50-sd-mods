from replay import *
from isp import fixture
from build import SOURCE
from fit_sectors import predict
from test_apps_s140 import SERVICES
import binascii
def originals(m,pc):
 m.files.update({'A:\\'+p.name:p.read_bytes() for p in SOURCE.parent.glob('ZCLR*.CFG')})
 if pc=='ir': del m.files['A:\\ZCLRB.CFG']

def launch(m,site=0x102f3f84,fail=False):
 u=m.u
 jobs=[]
 original=m.service
 def service(u,a,size,key):
  if key in ['cre','sta']:
   r=u.reg_read(UC_ARM_REG_R0)
   if key=='cre':
    t=struct.unpack('<14I',u.mem_read(r,56))
    assert t[1]==0x41 and t[3:5]==(0x26,16384)
    jobs.append(t[2])
   else:assert r==45
   u.reg_write(UC_ARM_REG_R0,(0 if fail else 45) if key=='cre' else 0)
   u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
  else:return original(u,a,size,key)
 # The emulator registers original bound callbacks at creation.
 m.sched=service
 def stub(u,a,size,d):
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 for addr in [0x1040d310,0x102f0bf4,0x10355eb2]:
  if not any(lo<=addr<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(addr&~4095,4096)
  u.hook_add(UC_HOOK_CODE,stub,None,begin=addr,end=addr)
 m.call(site,1 if site==0x102f3f84 else 0,end=site+8)
 if not fail and jobs:
  m.call(jobs[0],0,0,end=SERVICES['exd'])
  assert m.word(m.word(state+4)+0x1360)==2
  m.call(0x102f257c,0,end=0x102f2584)
  assert len(jobs)==1
 assert not m.position
 return jobs
def og(m,frame):
 for a in [0xc18c0000,0xc1816000,0xc18fa000]:
  if not any(lo<=a<=hi for lo,hi,_ in m.u.mem_regions()):m.u.mem_map(a,4096)
 m.u.mem_write(0xc18fa850,bytes(m.u.mem_read(0x11e1e384,32)))
 def grid(u,a,size,key):
  if key=='cre': assert m.word(u.reg_read(UC_ARM_REG_R0)+8)==0x11e16d69
  u.reg_write(UC_ARM_REG_R0,47 if key=='cre' else 0)
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 m.sched=grid
 for k,fn in frame.items():
  m.call(fn)
  assert m.sets[-1]==(2,5 if '25p' in k else 4,0),m.sets
 return m.sets
def run():
 log={'sha256':sha(raw),'backend':'Unicorn with WX services and RTOS stubs','tests':{}}
 def test(k,v=True):
  print(k,v,flush=True)
  log['tests'][k]=v
 assert binascii.crc_hqx(raw,0)==0
 for pc in (0,1,2):
  m,mount=make(pc)
  originals(m,'both')
  m.on_wait=None
  assert launch(m,0x102f257c if pc==2 else 0x102f3f84)
  d=data(m)
  assert d['name']=='EMBER.Z3D' and d['effect']==24 and d['generation']==4 and not m.written
  test('automatic PC '+str(pc),d)
  assert click(m)==0
  assert m.word(REQ)==0x3145564c
 m,mount=make(0)
 originals(m,'ir')
 m.on_wait=None
 assert launch(m)
 assert data(m)['name']=='IRVIBES.Z3D'
 upload,hs,h=fixture(m)
 coeff=np.frombuffer((HERE.parent/'sd-menu-ws/out/hue/IRVIBES.H32').read_bytes()[8:-4],'<i2').reshape(6,32)
 for i in (0,1):
  got=upload(i)[2]
  assert np.array_equal(got[:12],np.repeat(coeff&4095,2,axis=0))
  assert np.array_equal(got[12:],hs[12:])
  assert np.array_equal(upload(i,False,reset=False)[2],got)
 green=np.rint(255*predict(np.array([[0.,1.,0.],[114.5/255,156.7/255,120.3/255]]),coeff)).astype(int).tolist()
 assert green[0][0]>220 and green[0][1]<50 and green[1][0]>green[1][1]
 test('IR WS coefficients both IMP and green model',green)
 m.on_wait=m.script
 assert click(m)==0
 m.word(0xd0395ee4,0)
 assert m.menu('@ir','menu')==0
 assert 'INFRARED VIBES' in m.shots['@ir'][0] and data(m)['name']=='IRVIBES.Z3D'
 test('cancel keeps saved IR')
 m,mount=make(0)
 assert click(m)==0
 m.word(0xd0395ee4,0)
 assert m.menu('right','right','right','right','right','@first','ok')==0
 test('first click selection',[m.shots['@first'][0],data(m)])
 assert data(m)['name']=='IRVIBES.Z3D' and m.written
 fresh,_=make(2)
 fresh.files.update(m.written)
 fresh.on_wait=None
 assert launch(fresh)
 assert data(fresh)['name']==data(m)['name']
 test('OK saves and reboots')
 m,mount=make()
 root=mount(VIDEO)
 frame=mount(FRAME)
 assert 'VIDEO PROFILES' in root and len(frame)==2
 test('movie pages',list(root))
 test('frame actions',og(m,frame))
 m,mount=make()
 m.call(mount(VIDEO)['VIDEO PROFILES'])
 assert m.word(REQ)==0x53440001
 m.word(0xd0395ee4,0)
 assert m.menu('@video','menu')==0
 assert '3840X2560' in m.shots['@video'][3] and '3216X2160' in m.shots['@video'][4]
 test('VIDEO PROFILES drawn',m.shots['@video'][3:5])
 m,mount=make()
 originals(m,'ir')
 saved=m.files.copy()
 m.files.clear()
 def delayed(m,n):
  if n==3:m.files.update(saved)
 m.on_wait=delayed
 assert launch(m) and data(m)['name']=='IRVIBES.Z3D'
 test('delayed SD',m.waits)
 m,mount=make()
 assert click(m)==0
 m.word(0xd0395ee4,0)
 assert m.menu('ok')==0 and not data(m)['effect']
 fresh,_=make()
 fresh.files.update(m.written)
 fresh.on_wait=None
 assert launch(fresh) and not data(fresh)['effect']
 test('OFF survives reboot')
 for k in ['empty','no cubes','no pairs','missing marker','disabled']:
  m,mount=make()
  if k=='empty':m.files.clear()
  if k=='no cubes':m.files={p:v for p,v in m.files.items() if not p.endswith('.Z3D')}
  if k=='no pairs':m.files={p:v for p,v in m.files.items() if not p.endswith('.D4P')}
  if k=='missing marker':del m.files['A:\\DIRECT4.ON']
  if k=='disabled':
   cfg=struct.pack('<7I',0x3150465a,1,1,0,0,0,0)
   m.files['A:\\Z50A.CFG']=cfg+struct.pack('<I',binascii.crc32(cfg))
  m.on_wait=None
  launch(m)
  assert click(m)==77 and not data(m)['effect'] and not m.written,k
  if k=='empty':assert not mount(VIDEO) and not mount(FRAME)
  test('Nikon '+k)
 m,mount=make()
 m.on_wait=None
 launch(m,fail=True)
 assert click(m)==0
 test('task unavailable: manual fallback')
 m,mount=make()
 originals(m,'ir')
 m.on_wait=None
 profile=m.files['A:\\IRVIBES.D4P']
 m.files['A:\\IRVIBES.D4P']=profile[:-1]+bytes([profile[-1]^1])
 launch(m)
 assert not data(m)['effect'] and not data(m)['attempt']
 m.files['A:\\IRVIBES.D4P']=profile
 assert click(m)==0 and data(m)['name']=='IRVIBES.Z3D'
 test('corrupt sidecar rejected, successful retry')
 log['passed']=True
 (HERE/'report/wy-arm.json').write_text(json.dumps(log,indent=2))
if __name__=='__main__':run()



