from pathlib import Path
import sys,hashlib,json,struct
D=Path(__file__).resolve().parent
WZ=D.parent/'sd-menu-wz'
sys.path.insert(0,str(WZ))
import build
build.EG=D/'out/EG1630XY.BIN'
build.SOURCE=build.EG
build.EXPECTED='3afa14da5ef0549a291166531ad76f8277d3613b302da93d04c57850c60ca6a5'
if '--xx' in sys.argv:
 build.EG=build.SOURCE=D.parent/'sd-menu-xx/out/EG1630XX.BIN'
 build.EXPECTED='fe97a93241487dc2e870b0e989714313b0f2547f15a54aff180fad95647f7e3d'
build.HERE=D
from replay import *
import binascii
from isp import fixture
from test_wz import launch
from test_live import LCD,Y,UV
def select_mode(m,movie):
 m.movie=movie
 for addr,v in [(0xc24df5f4,movie),(0xc182c324,0x3500 if movie else 0),(0xc202a9d8,2*movie),(0xc18326f4,1-movie),(0xc18326f8,movie)]:
  m.word(addr,v)
 m.u.mem_write(0xc202ac4c+2,bytes([6 if movie else 9,0]))
 for off,v in [(0x200,0x300004 if movie else 0x300000),(0x204,((404 if movie else 480)<<16)|720),(0x240,768 if movie else 720),(0x250,768 if movie else 720),(0x260,0),(0x210,Y if movie else 0xed733000),(0x220,UV if movie else 0xed787600)]:
  m.word(LCD+off,v)
m,mount=make(1,config=False)
card_readback='--sd' in sys.argv
sd=Path('E:/') if card_readback else D/'kit'
if card_readback:assert sha((sd/'EG1630XY.BIN').read_bytes())==sha(raw)
m.files.clear()
m.files.update({'A:'+chr(92)+str(p.relative_to(sd)):p.read_bytes() for p in (sd/'MODS').rglob('*') if p.is_file() and p.suffix!='.CFG'})
