from xx_lab import *
# The base harness only bumps top even on free. Reuse freed same-sized
# allocations in this test, checking the live map on each allocation.
blocks={}
reserve=m.malloc
def recycle(size,limited=True):
    for ptr in blocks.get(size,[]):
        if ptr not in m.live:
            m.u.mem_write(ptr,b'\xa5'*size)
            m.live[ptr]=size
            return ptr
    ptr=reserve(size,limited)
    blocks.setdefault(size,[]).append(ptr)
    return ptr
m.malloc=recycle
up,stock,h=fixture(m)
u=m.u
# Measured Nikon CMAT from WW. Use ramp and unit gains to recover the
# actual per-channel mapping from the two emulated hardware register banks.
u.mem_write(tmp+512,struct.pack('<10h',990,29,6,4,1023,-3,0,17,1007,235))
for i in range(6):
 u.mem_write(m.word(tmp+768+4*i),struct.pack('<66H',*range(0,4096,64),4095,0))
for i in (2,3):u.mem_write(m.word(tmp+960+4*i),struct.pack('<258H',*([1024]*257),117))
m.word(0xc180afcc,tmp+32)
m.word(0xc180afc8,tmp+64)
m.word(tmp+68,1)
def capture():
    return tuple(bytes(m.u.mem_read(0x20380000+o,n)) for o,n in [(0xb00,20),(0x1400,768),(0x49f0,800),(0x5544,1032)])
def pick(*keys):
    assert click(m)==0
    m.word(0xd0395ee4,0)
    assert m.menu(*keys)==0
    assert not m.position and not m.word(m.word(state+4)+0x1364)
    assert 0x34ec not in m.live.values()
assert m.parse()>0
movie=int('--photo' not in sys.argv)
m.u.mem_map(0xed733000,0x100000)
select_mode(m,movie)
upload=up
def up(inst=0,full=True,reset=True):return upload(inst,full,movie=m.movie,reset=reset)
base=up()
print('stock',base[0],base[1][0,:5],base[2][:12,0],base[3][:,0])
start=capture()
sys.path.append(str(D.parent/'lut-xv'))
from colors import decode
log=[]
sys.path.append(str(D.parent/"lut-xv"))
from colors import chips,samples
from test_live import Y,UV
from make import names
rgb=np.array(list(chips.values()))
# 20 constant colour patches, passed as NV12 to the on-camera picker.
yuv=(rgb@np.array([[66,-38,112],[129,-74,-94],[25,112,-18]])+128)//256+[16,128,128]
cols=np.minimum(np.arange(768)//36,19)
u.mem_write(Y,np.tile(yuv[cols,0],(404,1)).astype('u1').tobytes())
u.mem_write(UV,np.tile(yuv[cols[::2],1:].reshape(-1),(202,1)).astype('u1').tobytes())
L,U,V=yuv.T
input_rgb=np.stack([298*(L-16)+409*(V-128),298*(L-16)-100*(U-128)-208*(V-128),298*(L-16)+516*(U-128)],axis=1)
input_rgb=np.clip((input_rgb+128)//256,0,255)
def inspect(m,n):
 if m.events and m.events[0]=='ok' and m.waits[-1]==30:
  c,a=m.osd()
  region=slice(720*75,720*400)
  m.coverage=[sum(1 for v in a[region] if v), c[720*2*75:720*2*400]==m.camera_picture[0][720*2*75:720*2*400]]
  m.label=m.text(0)
  m.foot=m.text(14)
  m.live_snap=capture()
  m.trial=data(m)
 m.script(m,n)
m.on_wait=inspect

all_names=['IRVIBES','NORDIC','EMBER','SILVER']+[f'LUT{k:02d}' for k in range(1,8)]+['SUNSET','ARCTIC']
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
 assert mm.u.mem_read(ptr+(restored['slot']-3)*816,816)==saved['A:\\MODS\\LUTS\\'+name.replace('Z3D','D4P')]
 return restored['generation']
for i in range(14):
 pick(*(['right']*5 if not i else ['right']),'ok')
 d=data(m)
 name=d['name']
 print(i,d,m.label,m.foot,flush=True)
 snap=capture()
 mat,cv,hs,g=up(0,True,reset=False)
 assert capture()==snap
 if i<13:
  assert name==all_names[i]+'.Z3D' and d['effect'] in (24,32) and not d['blocked']
  buf=m.files['A:\\MODS\\LUTS\\'+name.replace('Z3D','D4P')]
  _,curves,q,gains=decode(buf)
  print(cv[0,:5],hs[:12,0],g[:,0],g[:,-2])
  s=m.word(state+4);pipe=m.word(s+0x1334)
  assert bytes(u.mem_read(pipe+(d['slot']-3)*816,816))==buf
  assert np.array_equal(hs[:12]&4095,np.repeat(q&4095,2,axis=0))
  expected=np.rint(curves*4096).astype(int)
  expected[:,-1]=np.minimum(4095,(expected[:,-2]+expected[:,-1]*63+32)//64)
  assert np.array_equal(cv[:,:65],np.repeat(np.clip(expected,0,4095),2,axis=0)),(cv[:,-3:],expected[:,-2:])
  knots=[32,64,128,192,224]
  assert np.all(g[2:,knots]==np.rint(gains*1024)),g[:,knots]
  other=up(1,True,reset=False)
  for a,b in zip((mat,cv,hs,g),other):assert np.array_equal(a,b)
  if 5<=i<=10 and movie:np.savez(D/'report'/(name[:-4]+'.npz'),cv=cv,hs=hs,g=g,mat=mat)
  if 5<=i<=10:assert names[i-5] in m.label,m.label
  assert m.trial['effect']&128 and 'ISP4' in m.foot and m.coverage==[0,True] and m.live_snap==snap
  assert 'WAIT' not in m.foot
  # Repeat on non-identity base sectors. Check signed Q8 composition on both banks.
  src=(stock[:12].astype(int)+np.arange(32)%15-7)
  for k,row in enumerate(src):u.mem_write(m.word(h+k*4),(row&4095).astype('<u2').tobytes())
  alt=up(0)[2]
  for k in range(12):
   b=k%2;r=k//2;lo=b+(r%2)*2
   ref=(q[r&~1].astype(int)*src[lo]+q[r|1].astype(int)*src[lo+4]+128)>>8
   if r>=4:ref+=src[k]
   assert ((ref>=-2048)&(ref<=2047)).all()
   assert np.array_equal(alt[k]&4095,ref&4095)
   u.mem_write(m.word(h+k*4),stock[k].tobytes())
  up(0)
  assert capture()==snap
  assert snap!=start and sha(b''.join(snap)) not in hashes
  hashes.add(sha(b''.join(snap)))
  for target in [1-movie,movie]:
   select_mode(m,target)
   for inst in range(2):
    for a,b in zip((mat,cv,hs,g),up(inst)):assert np.array_equal(a,b),(target,inst,name)
   assert data(m)['name']==name and capture()==snap
  assert reboot(1-movie,m.files,name)==d['generation']
  print('verified',m.label,flush=True)
  log.append(dict(**d,register_hash=sha(b''.join(snap)),switch_back=True,reboot_other=True,trial=m.trial,live_same=m.live_snap==snap,alpha=m.coverage,label=m.label,footer=m.foot,sha256=sha(buf),hs_match=True,rgb_match=True,gain_match=True,both_processors=True))
 if i==13:assert name=='OFF' and not d['effect'] and capture()==start
assert len(log)==13
print('write',list(m.written))
assert set(m.written)=={'A:'+chr(92)+'MODS'+chr(92)+'CONFIG'+chr(92)+'ZCLR'+k+'.CFG' for k in 'AB'}
for name,b in m.written.items():assert len(b)==32 and binascii.crc32(b[:-4])==int.from_bytes(b[-4:],'little')

(D/'report'/(('sd-' if card_readback else '')+('arm.json' if movie else 'photo.json'))).write_text(json.dumps(dict(fw=sha(raw),movie=movie,profiles=log,off=True,camera=False),indent=2))





