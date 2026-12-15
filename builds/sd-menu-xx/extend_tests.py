from pathlib import Path
p=Path('test_lut.py')
s=p.read_text()
s=s.replace('base=up()', '''from test_wz import launch
from test_live import LCD,Y,UV
def select_mode(m,movie):
 m.movie=movie
 for addr,v in [(0xc24df5f4,movie),(0xc182c324,0x3500 if movie else 0),(0xc202a9d8,2*movie),(0xc18326f4,1-movie),(0xc18326f8,movie)]:
  m.word(addr,v)
 m.u.mem_write(0xc202ac4c+2,bytes([6 if movie else 9,0]))
 for off,v in [(0x200,0x300004 if movie else 0x300000),(0x204,((404 if movie else 480)<<16)|720),(0x240,768 if movie else 720),(0x250,768 if movie else 720),(0x260,0),(0x210,Y if movie else 0xed733000),(0x220,UV if movie else 0xed787600)]:
  m.word(LCD+off,v)
movie=int('--photo' not in sys.argv)
m.u.mem_map(0xed733000,0x100000)
select_mode(m,movie)
upload=up
def up(inst=0,full=True,reset=True):return upload(inst,full,movie=m.movie,reset=reset)
base=up()''')
s=s.replace('for i in range(14):', '''all_names=['IRVIBES','NORDIC','EMBER','SILVER']+[f'LUT{k:02d}' for k in range(1,8)]+['SUNSET','ARCTIC']
assert set(all_names)=={p.stem for p in (sd/'MODS/LUTS').glob('*.Z3D')}
hashes=set()
def reboot(other,saved,name):
 mm,_=make(1,config=False)
 mm.files=dict(saved)
 mm.u.mem_map(0xed733000,0x100000)
 select_mode(mm,other)
 send,_,_=fixture(mm)
 original=send(movie=other)
 mm.word(0xc180afc8,tmp+32)
 mm.on_wait=None
 assert launch(mm)
 restored=data(mm)
 assert restored['name']==name and restored['effect'] and not restored['blocked'],restored
 updated=send(movie=other,reset=False)
 assert any(not np.array_equal(a,b) for a,b in zip(original,updated))
 ptr=mm.word(mm.word(state+4)+0x1334)
 assert mm.u.mem_read(ptr+(restored['slot']-3)*816,816)==saved['A:\\\\MODS\\\\LUTS\\\\'+name.replace('Z3D','D4P')]
 return restored['generation']
for i in range(14):''')
s=s.replace("pick(*(['right']*5 if not i else ['right']),'ok')","pick('right','ok')")
s=s.replace('if 5<=i<=10:', 'if i<13:').replace("name==f'LUT{i-3:02d}.Z3D'","name==all_names[i]+'.Z3D'").replace('assert names[i-5] in m.label,m.label','if 5<=i<=10:assert names[i-5] in m.label,m.label')
s=s.replace("  np.savez(D/", "  if 5<=i<=10 and movie:np.savez(D/")
s=s.replace("  print('verified',m.label,flush=True)",'''  assert snap!=start and sha(b''.join(snap)) not in hashes
  hashes.add(sha(b''.join(snap)))
  for target in [1-movie,movie]:
   select_mode(m,target)
   for inst in range(2):
    for a,b in zip((mat,cv,hs,g),up(inst)):assert np.array_equal(a,b),(target,inst,name)
   assert data(m)['name']==name and capture()==snap
  assert reboot(1-movie,m.files,name)==d['generation']
  print('verified',m.label,flush=True)''')
s=s.replace('log.append(dict(**d,trial=',"log.append(dict(**d,register_hash=sha(b''.join(snap)),switch_back=True,reboot_other=True,trial=")
s=s.replace('assert len(log)==6','assert len(log)==13')
s=s.replace("('sd-arm.json' if card_readback else 'arm.json')","(('sd-' if card_readback else '')+('arm.json' if movie else 'photo.json'))")
s=s.replace('dict(fw=sha(raw),profiles=log','dict(fw=sha(raw),movie=movie,profiles=log')
p.write_text(s)
