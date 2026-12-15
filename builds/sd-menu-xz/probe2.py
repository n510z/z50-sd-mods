from probe import *
up=photo(m)
s=m.word(state+4)
ptr=m.word(s+0x1334)
def image():return sha(b''.join(bytes(m.u.mem_read(0x20380000+off,n)) for off,n in [(0xb00,20),(0x1400,768),(0x49f0,800),(0x5544,1032)]))
def wait(m,n):
 if m.waits[-1]==24:m.keys()
 else:m.script(m,n)
def pick(event,name,force=None):
 m.on_wait=None
 if force:
  if force=='surface':m.word(LCD+0x210,0);m.word(LCD+0x220,0)
  if force=='busy':m.word(0xd0395ee0,0x314e5552)
  if force=='scan':m.word(s+0xb04,1)
  def ready(cam,n):
   assert cam.waits[-1]==12
   if n-base==3:
    if force=='surface':select_mode(cam,cam.movie)
    if force=='busy':cam.word(0xd0395ee0,0)
    if force=='scan':cam.word(s+0xb04,0)
  base=len(m.waits)
  m.on_wait=ready
 m.word(REQ,0)
 assert click(m)==0 and m.word(REQ)==0x3145564c,(force,hex(m.word(REQ)))
 m.on_wait=wait
 m.word(0xd0395ee4,0)
 assert not m.menu(*event,'ok')
 assert not m.position and not m.word(s+0x1364) and 0x34ec not in m.live.values()
 d=data(m)
 assert d['name']==name+'.Z3D',d
 if force=='new_sensor':
  # A new ISP handle invalidates its old base table. Supply the first
  # camera configuration and compare it with the previous SUNSET bank.
  assert m.word(ptr+0x660)==tmp+0x80 and m.word(ptr+0x664)==0
  m.word(0xc180afc8,tmp+32)
  up(movie=m.movie)
  m.call(0x11e1e7d5,s)
 print("status",data(m),[hex(m.word(s+k)) for k in [0x136c,0x1370]],[hex(m.word(ptr+k)) for k in [0x660,0x664,0x670,0x2694]],hex(m.word(0xc180afc8)))
 assert bytes(m.u.mem_read(ptr+(d['slot']-3)*816,816))==m.files['A:\\MODS\\LUTS\\'+name+'.D4P']
 seen=image()
 up(movie=m.movie,reset=False)
 assert seen==image(),(seen,image())
 print(name,force,d['generation'],seen,flush=True)
 return seen
sun=pick(['left','left'],'SUNSET')
ice=pick(['right'],'ARCTIC','surface')
assert ice!=sun
assert sun==pick(['left'],'SUNSET','busy')
assert ice==pick(['right'],'ARCTIC','scan')
m.word(0xc180afc8,tmp+0x80)
assert sun==pick(['left'],'SUNSET','new_sensor')
m.on_wait=None
m.word(REQ,0)
m.word(0xd0395ee0,0x314e5552)
assert not click(m) and not m.word(REQ)
m.word(0xd0395ee0,0)
m.word(LCD+0x210,0);m.word(LCD+0x220,0)
assert not click(m) and m.word(REQ)==0x53440002
m.on_wait=wait
assert not m.menu('@backup','down','ok')
print(m.shots,data(m))
assert data(m)['name']=='ARCTIC.Z3D'
select_mode(m,0)
assert sun==pick(['left'],'SUNSET')
m.u.mem_write(0xc202ac4c+2,b'\x01\x00')
assert click(m)==77
m.u.mem_write(0xc202ac4c+2,b'\x09\x00')
select_mode(m,1)
up(movie=1)
assert ice==pick(['right'],'ARCTIC','surface')
assert sun==pick(['left'],'SUNSET','busy')
Path('report/repeat.json').write_text(json.dumps(dict(fw=sha(raw),sun=sun,ice=ice,recovered=['lcd','scan','closing','stale handle','list fallback','switch','other tile']),indent=2))


