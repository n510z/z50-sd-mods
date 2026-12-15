# XU menu/worker test = test_t.py adapted to XU (floor 30 -> second request on pass 41, layout-only badge,
# player copy substitution off) + regressions for the blinking badge.
# Executable Thumb code in Unicorn; layout states are fed from recorded USB pages. Not a camera test.
from pathlib import Path
import sys,json,struct,hashlib
D=Path(__file__).resolve().parent
XM=D.parent/'sd-menu-xm'
sys.path.insert(0,str(XM))
from test_menu_play import lab,FRAME,Test
from unicorn import UcError
from unicorn.arm_const import UC_ARM_REG_R6,UC_ARM_REG_R8
TAG=0x33475657
N=41   # worker passes per phase: floor 30 (low byte 1 -> 30 after 29 passes) + 13 stable samples
rows=[json.loads(line) for line in (XM/'report/play-20261216-091727/xm-og30/session-092435.jsonl').read_text().splitlines()[:3]]
physical=json.loads((D.parent/'sd-menu-xp/report/XP-usb-movies.json').read_bytes())
xqcam=json.loads((D.parent/'sd-menu-xq/report/handoff-usb.json').read_bytes())   # XQ camera after the 1080p files
keys='request active tall map imp ring preview capacity rec error pending depth encoded avc1 sensor_word guard deferred busy1b wait1c wait1d pool1c pool1d busy2d busy2e busy1c busy1d capacity1d capacity1b'.split()
assert xqcam['map']==TAG and xqcam['sensor_word']&255==6 and xqcam['imp']==0xefc2c000

def rig(path):
 fw=path.read_bytes()
 lab.build.EG=path
 m,mount=lab.prepare(False)
 m.u.mem_write(0x11e13000,fw[0x11e13000-0x10020000:])
 for n in ('MOD01.Z50','OG30.LAB'):m.files['A:\\'+n]=(XM/'out'/n).read_bytes()
 menu=list(mount(FRAME).items())
 lab.og(m,{})
 m.call(menu[1][1])
 s=m.word(0xd0395ef4)
 addr=dict(zip(keys,struct.unpack_from('<28I',fw,0x11e192a8-0x10020000)))
 for a in [*addr.values(),0xc261ef00,0xc202dd38,0xc24e96fc,0xc24e9700,0xc24e9704]:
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
  m.word(0xc24e9700,4);m.word(0xc24e9704,0)
 def tick():return m.call(0x11e145c4,s)
 def display(v):
  m.u.reg_write(UC_ARM_REG_R6,v)
  m.call(0x11e18d60,end=0x11e1fa36)
  return bytes(m.u.mem_read(m.u.reg_read(UC_ARM_REG_R8),11))
 def pick(i):
  j=len(m.sets)
  m.call(menu[i][1])
  actions=m.sets[j:]
  assert actions==([(1,4,0)] if i==1 else [(1,5,0),(2,5,0)]),actions
  assert m.word(s+0x1698)==(1 if i==1 else 0)
  return actions
 return feed,tick,display,pick

def xq_camera_phase(path):
 """OG30 selected, camera shows the XQ physical Full HD state (map = stale WV tag). Ticks until the second request."""
 fw,m,menu,s,addr=rig(path)
 feed,tick,display,pick=tools(m,menu,s,addr)
 feed(rows[0]);j0=len(m.sets);pick(1);feed(xqcam)
 j=len(m.sets);calls=0
 while calls<300:
  tick();calls+=1
  if len(m.sets)>j or not m.word(s+0x1698):break
 return dict(worker_calls=calls,requests=[list(x) for x in m.sets[j0:]],worker_counter=m.word(s+0x1698))

report=dict(physical=False,scope='Unicorn: XU menu + worker ticks, layout states fed from USB pages (XM session, XP after-USB, XQ camera snapshot). No camera, sensor, scheduler, encoder or decoder.')
# 0. negative control: XQ on the XQ camera state never sends the second request (the bug)
xq=xq_camera_phase(D.parent/'sd-menu-xq/out/EG1630XQ.BIN')
assert xq['requests']==[[1,4,0]] and xq['worker_counter']==0,xq
report['xq_on_xq_camera_state']=xq
# 1. XU on the same state: second request [2,4,0] after the usual 41 worker calls
xt=xq_camera_phase(D/'out/EG1630XU.BIN')
assert xt['requests']==[[1,4,0],[2,4,0]] and xt['worker_calls']==N and xt['worker_counter']==257,xt
report['xu_on_xq_camera_state']=xt

# 2. full XQ test sequence on XU (unchanged expectations except the badge text)
path=D/'out/EG1630XU.BIN'
fw,m,menu,s,addr=rig(path)
feed,tick,display,pick=tools(m,menu,s,addr)
m.sets.clear() if hasattr(m.sets,'clear') else None
pick(0);pick(1)
feed(rows[1])
assert display(31)==b'OG30 WAIT  '
for i in range(N-1):assert tick()==31
assert m.sets[-1]==(1,4,0)
assert tick()==31 and m.sets[-1]==(2,4,0)
feed(physical)
for i in range(N-1):assert tick()==31
assert tick()==30 and m.word(s+0x1698)==0 and display(30)==b'XU 2160 30P'
report['positive_xm_session']=True
for idx in [0,1,2,1,0,1,2]:
 pick(idx)
 if idx!=1:
  assert m.word(0xd038eae8)==(0x39303457 if idx==2 else 0)
  assert m.word(0xd038eae0)==0x3532474f
# 3. every field still blocks the Full HD phase when flipped (map: 0^1 and TAG^1)
blocked={}
for key,value in [(k,None) for k in ('imp','preview','capacity','pool1c','pool1d','busy2e','busy1d','wait1d','capacity1d','map','rec','error','active','request','sensor_word','tall','deferred')]+[('map',TAG^1),('map',0xffffffff)]:
 feed(rows[0]);pick(1);feed(rows[1])
 m.word(addr[key],m.word(addr[key])^1 if value is None else value)
 j=len(m.sets)
 for k in range(258):tick()
 assert not m.word(s+0x1698) and len(m.sets)==j,(key,value)
 blocked[key if value is None else f'{key}={value:#x}']='no final request'
report['blocked']=blocked
# 4. stale tag in Full HD is accepted for the same physical pools as map 0
feed(rows[0]);pick(1);feed(rows[1],map=TAG)
j=len(m.sets)
for k in range(N):tick()
assert len(m.sets)==j+1 and m.sets[-1]==(2,4,0)
report['fhd_stale_tag_accepted']=True
# 5. phase 1 (OG30 layout) still needs exactly the tag: WV pools with map 0 never become ready
feed(physical,map=0)
for k in range(260):tick()
assert not m.word(s+0x1698) and display(30)==b'OG30 WAIT  ' and m.sets[-1]==(2,4,0)
report['wv_needs_tag']=True
# 6. stale Full HD layout after the second request is rejected (XQ test)
feed(rows[0]);pick(1);feed(rows[1])
for k in range(N):tick()
j=len(m.sets)
feed(rows[0])
for k in range(260):tick()
assert display(30)==b'OG30 WAIT  ' and not m.word(s+0x1698) and len(m.sets)==j
report['stale_rejected']=True
# 7. another profile cancels a pending OG30 preparation
feed(rows[0]);pick(1);feed(rows[1])
for k in range(N-1):tick()
pick(0);j=len(m.sets)
for k in range(268):tick()
assert len(m.sets)==j
report['preempted']=True
# 8. REC during the Full HD phase cancels (guard); stays honest: camera then records Full HD
feed(rows[0]);pick(1);feed(rows[1],rec=1)
j=len(m.sets)
for k in range(20):tick()
assert len(m.sets)==j and not m.word(s+0x1698)
report['rec_during_fhd_cancels']='cancelled, no OG30 request; the clip is Full HD (no REC block in XU)'
# 9. badge stays on in the finished OG30 layout while REC, error, movie_prep and busy flags change
feed(physical);assert display(30)==b'XU 2160 30P'
steady={}
for key,val in [('rec',1),('error',1),('busy1b',1),('wait1c',1),('wait1d',1),('busy2d',1),('busy2e',1),('busy1c',1),('busy1d',1),('deferred',1),('pending',6)]:
 feed(physical,**{key:val})
 assert display(30)==b'XU 2160 30P',key
 steady[key]='badge steady'
feed(physical);m.u.mem_write(0xc18c0609,b'\x01')
assert display(30)==b'XU 2160 30P';steady['movie_prep']='badge steady'
m.u.mem_write(0xc18c0609,b'\x00')
# ...but the layout identity still decides: wrong pool, tall geometry, other profile -> OG30 WAIT
for key,val in [('imp',0xefc2c000),('preview',0xbb4e8000),('tall',1),('active',0x3532474f)]:
 feed(physical,**{key:val})
 assert display(30)==b'OG30 WAIT  ',key
 steady[key+'_wrong']='OG30 WAIT'
report['badge']=steady
# 10. phase 0 still waits for movie_prep 0 before committing the switch
feed(rows[0]);pick(1);feed(rows[1]);m.u.mem_write(0xc18c0609,b'\x01')
j=len(m.sets)
for k in range(258):tick()
assert len(m.sets)==j and not m.word(s+0x1698)
m.u.mem_write(0xc18c0609,b'\x00')
report['phase0_needs_movie_prep_0']=True
# 11. player: copy substitution off, stock bytes at 0x102c07a8
assert fw[0x102c07a8-0x10020000:0x102c07b4-0x10020000]==bytes.fromhex('474912a80c312bf0c6f808b3')
report['player_route']='stock open (no Z50PLAY substitution)'
import player,osd,model
report['player']=player.run()
report['osd']=osd.run(rig,tools,rows,physical)
model.run(*report['player']['replay'][:2],report['player']['replay'][4])
report['sha256']=hashlib.sha256(fw).hexdigest()
(D/'report/tests.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='player'},indent=1))
print('OK')


