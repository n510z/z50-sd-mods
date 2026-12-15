from xx_lab import *
tests=[]
for start in [0,1]:
 m,_=make(1,config=False)
 m.files={'A:\\'+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file() and p.suffix!='.CFG'}
 m.u.mem_map(0xed733000,0x100000)
 select_mode(m,start)
 m.u.mem_write(tmp+128,bytes(416))
 def tone(cam,k):return [v[:410] for v in cam.tone(k)]
 orig=tone(m,0)
 assert m.parse()>0
 for name in ['LOG10','LOG12','CINE','WARM']:
  assert click(m)==0
  m.word(0xd0395ee4,0)
  def inspect(cam,n):
   if cam.waits[-1]==24:cam.keys();return
   cam.script(cam,n)
  m.on_wait=inspect
  assert not m.menu('right','ok')
  buf=m.files['A:\\MODS\\LUTS\\'+name+'.NKC']
  rows=[buf[16+412*j:426+412*j] for j in range(3) for _ in range(2)]
  assert rows!=orig
  for movie in [start,1-start,start]:
   select_mode(m,movie)
   for k in [0,1]:
    assert tone(m,k)==rows,(name,movie,k)
  mm,_=make(1,config=False)
  mm.files=dict(m.files)
  mm.u.mem_map(0xed733000,0x100000)
  select_mode(mm,1-start)
  mm.on_wait=None
  assert launch(mm)
  for k in [0,1]:assert tone(mm,k)==rows,(name,start,k,data(mm))
  tests.append(dict(name=name,movie=start,curve=sha(b''.join(rows)),reboot_other=True))
  print(tests[-1])
(D/'report'/('sd-tone.json' if card_readback else 'tone.json')).write_text(json.dumps(dict(fw=sha(raw),tests=tests),indent=2))


