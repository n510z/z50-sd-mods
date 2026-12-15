from xx_lab import *
from test_library import SETUP
exec(Path("test_lut.py").read_text().split('from xx_lab import *')[1].split('up,stock,h=fixture(m)')[0])
sd=Path('E:/') if '--sd' in sys.argv else Path('kit')
m.files.update({'A:'+chr(92)+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file()})
task=sys.argv[1]
menu=r'A:\MODS\MENU\MOD03.Z50'
app=r'A:\MODS\APPS\VIDLUT.NKA'
if '--sd' not in sys.argv:
 m.files[menu]=Path('video/MOD03.Z50').read_bytes()
 m.files[app]=Path('video/VIDLUT.NKA').read_bytes()
assert m.files[menu]==Path('video/MOD03.Z50').read_bytes() and m.files[app]==Path('video/VIDLUT.NKA').read_bytes()
if '--v1' in sys.argv:
 m.files[app]=Path('report/video/v1-card/VIDLUT.NKA').read_bytes()
if task=='direct':del m.files[r'A:\MODS\CONFIG\DIRECT4.ON']
if task=='bad':
 fp=r'A:\MODS\LUTS\ARCTIC.D4P'
 m.files[fp]=bytes(len(m.files[fp]))
u=m.u
rec=0xc1816a40
for addr in [rec,0x101acc7a]:
 if not any(lo<=addr<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(addr&~4095,4096)
select_mode(m,1)
m.on_wait=None
up,stock,h=fixture(m)
single=task in ('odd','oddprep','missing','oddoff','oddrepeat','oddreset')
if single:
 # RGB source bits 1/3/5 only. Feed Nikon P25 via the actual ARM upload.
 # Keep the independent tone, matrix, gain and hue groups unchanged.
 for i in range(6):
  ptr=tmp+768+4*i
  if not i%2 or (task=='missing' and i==5):m.word(ptr,0)
  else:u.mem_write(m.word(ptr),struct.pack('<66H',*range(0,4096,64),4095,0))
if single or task in ('rgb','cold','normal','repeat','tone'):
 u.mem_write(tmp+512,struct.pack('<10h',990,29,6,4,1023,-3,0,17,1007,235))
m.word(0xc180afc8,tmp+32)
m.word(tmp+256+23*4,tmp+0x2200)
for i in range(6):
 m.word(tmp+0x2200+i*4,tmp+0x2400)
u.mem_write(tmp+0x2400,struct.pack('<206H',*range(206)))
m.word(0xd0395ee4,0)
assert m.parse()>0
up(movie=1)
s=m.word(state+4)
d=m.word(s+0x1334)
if single:
 seen=m.word(d+0x664)&0x1fffff
 assert seen==(2097130 if task!='missing' else 2097098) and m.word(d+0x2690)==63,hex(seen)
 print('P25 fixture',hex(m.word(d+0x664)),seen,flush=True)
def capture():
 return tuple(bytes(u.mem_read(0x20380000+o,n)) for o,n in [(0xb00,20),(0x1400,768),(0x49f0,800),(0x5544,1032)]+[(0x3900+i*416,410) for i in range(6)])
rows={}
for j in range(11,m.word(m.p)):
 p=m.p+256+20*j
 if m.word(p+8) in (2,3,6):rows[bytes(u.mem_read(m.word(p+4),14)).split(b'\0')[0].decode()]=p
