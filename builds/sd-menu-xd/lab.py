from build_xd import *
sys.path.insert(0,str(WZ))
import build
build.EG=FW
build.HERE=HERE
from replay import *
from isp import fixture
from test_wz import launch,og
from test_library import FRAME,VIDEO
def prepare(photo=True,pc=2,saved=True):
 m,mount=make(pc)
 m.files.update({'A:\\'+f.name:f.read_bytes() for f in (HERE.parent/'sd-menu-xa/ir2').iterdir()})
 if saved:m.files.update({'A:\\'+f.name:f.read_bytes() for f in (HERE/'report').glob('*.CFG')})
 if photo:
    m.movie=0
    m.word(0xc24df5f4,0)
    m.word(0xc182c324,0)
    m.word(0xc202a9d8,0)
    m.word(0xc18326f4,1)
    m.u.mem_write(0xc202ac4c+2,b'\x09\x00')
    for off,v in [(0x200,0x300000),(0x204,(480<<16)|720),(0x240,720),(0x250,720),(0x260,0),(0x210,0xed733000),(0x220,0xed787600)]:m.word(LCD+off,v)
    m.u.mem_map(0xed733000,0x100000)
 return m,mount
if __name__=='__main__':
 for photo in (True,False):
    m,mount=prepare(photo)
    up,_,_=fixture(m)
    up(movie=m.movie)
    m.word(0xc180afc8,tmp+32)
    m.on_wait=None
    print(launch(m),data(m),m.waits)
    print('click',click(m),hex(m.word(REQ)),data(m))
    m.word(0xd0395ee4,0)
    m.on_wait=m.script
    if m.word(REQ):print('menu',m.menu('right','ok'),data(m))
 m,mount=prepare(False)
 print(og(m,mount(FRAME)))
