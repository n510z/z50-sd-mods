from pathlib import Path
import sys
def load_file(n):return Path(n+'.py').read_text(encoding='utf-8-sig')
installed='--sd' in sys.argv
overlay="""
kit=Path('cal3/card')
for f in kit.rglob('*'):
 if f.is_file():
  name='A:'+chr(92)+str(f.relative_to(kit))
  if not installed:m.files[name]=f.read_bytes()
  assert m.files[name]==f.read_bytes(),name
"""
if sys.argv[1]=='video':
 sys.argv[1]='oddprep'
 v=load_file('video_lab')
 v=v[:v.index("if '--sd' not in sys.argv:")]+overlay+"app=r'A:\\MODS\\APPS\\CALVID.NKA'\n"+v[v.index("if '--v1' in sys.argv:"):]
 exec(v)
 for i in range(1,18):
  p=tmp+0x5000+i*80
  fn='ZC%02d.Z3D'%i
  u.mem_write(p,struct.pack('<5I',p+32,p+48,6,0,2))
  u.mem_write(p+32,b'CAL\0')
  u.mem_write(p+48,fn.encode()+b'\0')
  rows[fn]=p
 # Initialize both hardware banks to the neutral Nikon ramp, as observed
 # on the card after a previous cube was switched off. P25 has odd rows only.
 for name in ['ZC01.Z3D','OFF']:
  assert not m.call(0x11e1b289,s,rows[name],1,0)
  up(movie=1,reset=False)
 v=load_file('test_video').replace('VIDEO LUT','CAL VIDEO')
 v=v[v.index('assert len(order)'):]
 order=['OFF']+['ZC%02d.Z3D'%i for i in range(1,18)]
 v=v.replace("m.menu('down','down',*","m.menu('down','down','down','down','down',*").replace("b'\\x01'","b'\\x03'").replace("out=Path('report/video/v2')","out=Path('cal3')").replace("task+('-v1'","'video'+('-v1'")
 v=v.replace("order+[before['name']]","order+[before['name'] or 'OFF']")
 v=v.replace("after['name']==before['name']", "((after['name'] or 'OFF')==(before['name'] or 'OFF'))")
 # Simulate one missed sparse dispatch at the V3 SEA GLASS boundary.
 fault=[]
 def observe(u,a,size,arg):
  if fault or not m.word(rec) or not 33000<=m.clock-started<33080:return
  if not u.reg_read(UC_ARM_REG_R3)==0x11e1f40c:return
  ret=u.reg_read(UC_ARM_REG_LR)&~1
  def miss(u,a,size,arg):
   if not fault:
    fault.append(m.clock-started)
    m.word(d+0x88c,0)
  u.hook_add(UC_HOOK_CODE,miss,None,begin=ret,end=ret)
 u.hook_add(UC_HOOK_CODE,observe,None,begin=0x11e1bcb8,end=0x11e1bcb8)
 skipped={}
 if '--drop' in sys.argv:
  def lose(u,a,size,_):
   if not m.word(rec):return
   idx=(m.clock-started)//3000
   # In the affected intervals, suppress the whole job's normal
   # RGB vector writes, keeping only the staggered retries.
   if idx in (2,3,7,11,12) and u.reg_read(UC_ARM_REG_R1)==d+0x748:
    skipped[idx]=skipped.get(idx,0)+1
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
  u.hook_add(UC_HOOK_CODE,lose,None,begin=0x100e26bc,end=0x100e26bc)
  v=v.replace("'video'+('-v1'", "'drops'+('-v1'")
 exec(v)
 if '--drop' in sys.argv:
  print('interrupted writes',skipped)
  assert len(skipped)==5 and min(skipped.values())>=4
 print('fault',fault,[x for x in log.splitlines() if 'RETRY' in x])
 assert fault and 'RETRY 11 1 OK' in log
 assert log.count('CHK ')==72 and log.count('AGAIN OK')==51 and 'AGAIN MISS' not in log
 print('RGB checks', [l for l in log.splitlines() if l.startswith('RGB RETX')])
 assert log.count('RGB RETX ')==17 and log.count(' SENT 10 READBACK 10')==17
 print('trace',len(log),log[-240:])
else:
 src=load_file('test_batch').split('def run(')[0].replace('names[:24]','names[:100]').replace('0x220*24','0x220*100')
 exec(src)
 m,mount=make(1,config=False)
 sd=Path('E:/') if '--sd' in sys.argv else Path('kit')
 m.files={'A:'+chr(92)+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file()}
 for p in (sd/'DCIM/100NZ_50').glob('*'):
  if p.is_file():m.files[FOLDER+p.name]=b'old'
 if not installed:m.files[FOLDER+'DSC_0171.JPG']=b'fixture'
 exec(overlay)
 exec(load_file('test_lut').split('from xx_lab import *')[1].split('up,stock,h=fixture(m)')[0])
 up=photo(m)
 up(movie=0)
 u=m.u;s=m.word(state+4)
 before=data(m)
 m.word(0xd0395ee4,0)
 if not any(lo<=0x101acc7a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(0x101ac000,4096)
 keys=[];osd=[];shots=[]
 def hook(u,addr,size,_):
  keys.append(m.word(m.word(u.reg_read(UC_ARM_REG_R0)+4))&0xc0000000)
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 u.hook_add(UC_HOOK_CODE,hook,None,begin=0x101acc7a,end=0x101acc7a)
 def wait(m,n):
  step=m.waits[-1]
  if step==50 and 'CAL PHOTO' in m.text(5):
   msg=m.text(6)[1:29].strip()
   if msg not in osd:osd.append(msg)
   return
  if not keys and m.events and step not in [24,25]:m.script(m,n)
  if keys and step==25 and len([k for k in osd if 'PRESS SHUTTER' in k])>len(shots):
   assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0
   i=len(shots);name=data(m)['name']
   assert name==('ZC%02d.Z3D'%i if i else 'OFF'),name
   shots.append(name)
   m.files[FOLDER+'DSC_%04d.JPG'%(172+i)]=b'fixture'
 m.on_wait=wait
 assert not m.call(mount(SETUP)['APPS'])
 m.word(0xd0395ee0,0x314e5552)
 m.menu('down','down','down','down','@cal-apps','ok')
 log=next((b.decode() for p,b in m.written.items() if '\\LUT0' in p),'')
 print(keys,osd,shots,len(log),log[-180:],data(m))
 assert keys==[0x80000000,0] and len(shots)==18 and 'DONE 18' in log and len(m.written)==1
 assert (before['name'] or 'OFF')==(data(m)['name'] or 'OFF') and before['generation']==data(m)['generation']
 Path('cal3/photo'+('-sd' if installed else '')+'.json').write_text(json.dumps(dict(app=sha(m.files[r'A:\MODS\APPS\CALPIC.NKA']),fw=sha(raw),shots=shots,log=log,physical=False),indent=1))

