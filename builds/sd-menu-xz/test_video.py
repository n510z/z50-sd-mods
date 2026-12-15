from video_lab import *
order=['OFF']+[arg for arg in rows if arg!='OFF']
assert len(order)==18,order
before=data(m)
base=capture()
expect=[]
legacy='--v1' in sys.argv
complete=(single and task!='missing' and not legacy) or task in ('normal','prep','seed','repeat','off','cold','rgb','tone','reset')
if complete:
 for arg in order+[before['name']]:
  assert not m.call(0x11e1b289,s,rows[arg],1,0)
  up(movie=1,reset=False)
  expect.append(capture())
 assert len(set(expect[:18]))==18 and expect[-1]==base
 if task=='tone':
  assert not m.call(0x11e1b289,s,rows['LOG12.NKC'],1,0)
  up(movie=1,reset=False)
  base=capture()
 if task in ('off','cold','oddoff'):
  assert not m.call(0x11e1b289,s,rows['OFF'],1,0)
  m.word(s+12,0);m.call(0x11e19b5b,s,s)
  up(movie=1,reset=False)
  base=capture()
 if task=='cold':
  u.mem_write(d+0x660,bytes(0x203c))
  m.word(s+0x136c,0)
 before=data(m)
if task=='photo':select_mode(m,0)
if task=='seed':m.word(d+0x2690,0)
if task=='blank':
 m.word(d+0x2690,0)
 u.mem_write(0x20383900,bytes(416*6))
from test_apps_s140 import SERVICES
def guard(u,addr,size,name):
 assert not m.word(rec),('I/O or allocation while REC',name)
for name in ['open','read','read_handle','write','malloc','free']:
 addr=SERVICES[name]
 u.hook_add(UC_HOOK_CODE,guard,name,begin=addr,end=addr)
keys=[];osd=[];samples=[];timing=[];armed=0;started=0;ended=0
def hook(u,addr,size,_):
 keys.append(m.word(m.word(u.reg_read(UC_ARM_REG_R0)+4))&0xc0000000)
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,hook,None,begin=0x101acc7a,end=0x101acc7a)
def wait(m,n):
 global armed,started,ended
 step=m.waits[-1]
 if step==50 and 'VIDEO LUT' in m.text(5):
  msg=m.text(6)[1:29].strip()
  if msg not in osd:osd.append(msg)
  if msg.startswith(('AFTER THIS','READY / REC')):armed=m.clock
  return
 if not keys and m.events and step not in [24,25,5]:
  m.script(m,n);return
 if not armed or ended:return
 if not started and m.clock-armed>800 and task!='timeout':
  started=m.clock;m.word(rec,1)
  if task in ('reset','oddreset'):
   m.word(d+0x2690,0)
   m.word(d+0x660,tmp+0x3800)
   m.word(0xc180afc8,tmp+0x3800)
   m.word(tmp+0x3804,0)
  if task in ('prep','reset','oddprep','oddreset'):u.mem_write(0xc18c0609,b'\x01')
 if not started:return
 assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0
 dt=m.clock-started
 if dt>=(len(samples)*3000+1000) and len(samples)<18:
  samples.append(capture());timing.append((dt,m.word(s+0x1350),m.word(d+0x66c)))
 if task=='cancel' and 6500<dt<6600:m.keys('menu')
 if task=='busy' and 8700<dt<9900:m.word(d+0x670,1)
 elif task=='busy':m.word(d+0x670,0)
 if dt>=(8200 if task in ('early','cancel') else 55100):
  m.keys();ended=m.clock;m.word(rec,0);u.mem_write(0xc18c0609,b'\0')
m.on_wait=wait
assert m.call(mount(SETUP)['APPS'])==0
m.word(0xd0395ee0,0x314e5552)
rc=m.menu('down','down',*(['@vidmenu'] if task=='normal' else []),'ok')
if task in ('repeat','oddrepeat'):
 assert len(samples)==18 and samples==expect[:18] and capture()==base
 assert len(m.written)==1
 m.word(0xd0395ee0,0);m.word(0xd0395ee4,0);m.keys() # RTOS task exit, as in loader.c
 keys.clear();osd.clear();samples.clear();timing.clear();armed=started=ended=0
 assert m.call(mount(SETUP)['APPS'])==0
 m.word(0xd0395ee0,0x314e5552)
 rc=m.menu('down','down','ok')
 assert len(m.written)==2,m.written.keys()
after=data(m)
log=next((b.decode() for p,b in reversed(m.written.items()) if '\\VID' in p),'')
print(task,rc,osd,keys,'samples',len(samples),'after',after,log[-160:],flush=True)
if task in ('reset','oddreset'):assert 'REC TONES RELOADED' in log,log
assert all('VID0' in p for p in m.written)
if task=='direct':assert not after['direct'] and not (after['effect']&~64)
else:assert after['effect']==before['effect'] and after['name']==before['name'] and before['generation']==after['generation']
if task not in ['blank','direct','photo','bad']:
 assert keys==[0x80000000,0],keys
 assert capture()==base, 'restore registers'
if complete:
 if single:
  assert 'LIVE SEEN 2097130 TONES 63' in log,log
  assert 'START REC' in log and log.count(' sample=')==18
 assert len(samples)==18 and 'DONE 18' in log and 'RESTORED' in log,log
 assert samples==expect[:18],[(order[i],timing[i],[k for k in range(10) if a[k]!=b[k]]) for i,(a,b) in enumerate(zip(samples,expect)) if a!=b]
else:
 assert 'DONE 18' not in log
 if legacy:
  print(log,flush=True)
  assert log==Path('report/video/v1-card/VID00001.TXT').read_bytes().decode() and not started
 else:assert dict(missing='ISP SOURCES',photo='SET DIAL TO VIDEO',bad='PRELOAD FAILED',busy='MISSED STEP',cancel='CANCEL',timeout='NO REC',early='STOPPED EARLY',blank='ISP SOURCES',direct='CHECK DIRECT4')[task] in log+' '.join(osd)
out=Path('report/video/v2')
out.mkdir(exist_ok=True)
(out/(task+('-v1' if legacy else '-sd' if '--sd' in sys.argv else '')+'.json')).write_text(json.dumps(dict(fw=sha(raw),app=sha(m.files[app]),menu=sha(m.files[menu]),log=log,osd=osd,physical=False,order=order,timing=timing,hashes=[sha(b''.join(s)) for s in samples]),indent=1))

