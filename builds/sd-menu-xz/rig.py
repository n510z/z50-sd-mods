from pathlib import Path
import sys,json,struct,hashlib
D=Path(__file__).resolve().parent
XM=D.parent/'sd-menu-xm'
sys.path.insert(0,str(XM))
from test_menu_play import lab,FRAME,Test
from unicorn import UcError
from unicorn.arm_const import UC_ARM_REG_R6,UC_ARM_REG_R8
TAG=0x33475657
rows=[json.loads(line) for line in (XM/'report/play-20261216-091727/xm-og30/session-092435.jsonl').read_text().splitlines()[:3]]
physical=json.loads((D.parent/'sd-menu-xp/report/XP-usb-movies.json').read_bytes())
xqcam=json.loads((D.parent/'sd-menu-xq/report/handoff-usb.json').read_bytes())   # XQ camera after the 1080p files
keys='request active tall map imp ring preview capacity rec error pending depth encoded avc1 sensor_word guard deferred busy1b wait1c wait1d pool1c pool1d busy2d busy2e busy1c busy1d capacity1d capacity1b'.split()
assert xqcam['map']==TAG and xqcam['sensor_word']&255==6 and xqcam['imp']==0xefc2c000

def rig(path,mod=None):
 fw=path.read_bytes()
 lab.build.EG=path
 m,mount=lab.prepare(False)
 m.u.mem_write(0x11e10000,fw[0x11e10000-0x10020000:])
 m.files.clear()
 m.files.update({'A:'+chr(92)+str(p.relative_to(D/'kit')):p.read_bytes() for p in (D/'kit/MODS').rglob('*') if p.is_file()})
 menu=list(mount(FRAME).items())
 lab.og(m,{})

 s=m.word(0xd0395ef4)
 addr=dict(zip(keys,struct.unpack_from('<28I',fw,0x11e192a8-0x10020000)))
 for a in [*addr.values(),0xc261ef00,0xc18c0609,0xc202dd38,0xc24e96fc,0xc24e9700,0xc24e9704]:
  try:m.word(a)
  except UcError:m.u.mem_map(a&~4095,4096)
 return fw,m,menu,s,addr

def tools(m,menu,s,addr):
 def feed(r,**over):
  r=dict(r,**over)
  for k,a in addr.items():m.word(a,r[k])
  mid=r['sensor_word']&255==6
  m.word(0xc261ef00,2 if mid else 3)
  m.word(0xc24e96fc,1 if mid else 2)
  m.word(0xc24e9700,5 if r["tall"] else 4);m.word(0xc24e9704,0)
 def tick():return m.call(0x11e145c4,s)
 def display(v):
  m.u.reg_write(UC_ARM_REG_R6,v)
  m.call(0x11e1fa2a,end=0x11e1fa36)   # XW: enter at the hooked site, not at the old XF stub
  return bytes(m.u.mem_read(m.u.reg_read(UC_ARM_REG_R8),11))
 def pick(i):
  j=len(m.sets)
  m.call(menu[i][1])
  actions=m.sets[j:]
  assert actions==([(1,4,0)] if i==1 else [(1,5,0)]),actions
  assert m.word(s+0x1698)&0xf00==0x100
  return actions
 return feed,tick,display,pick

