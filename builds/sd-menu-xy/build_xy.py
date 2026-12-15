from pathlib import Path
import struct,hashlib,json,binascii,shutil
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
assert __debug__
D=Path(__file__).resolve().parent
XX=D.parent/'sd-menu-xx'
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
base=0x10020000
src=(XX/'out/EG1630XX.BIN').read_bytes()
assert sha(src)=='fe97a93241487dc2e870b0e989714313b0f2547f15a54aff180fad95647f7e3d' and not crc(src)
buf=bytearray(src[:-2])
edits=[]
def get(addr,n):return src[addr-base:addr-base+n]
def change(addr,old,new,reason):
 assert len(old)==len(new) and get(addr,len(old))==old==buf[addr-base:addr-base+len(old)],(hex(addr),old.hex(),get(addr,len(old)).hex())
 buf[addr-base:addr-base+len(new)]=new
 edits.append(dict(site=hex(addr),length=len(new),reason=reason))
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def asm(a,s):return bytes(ks.asm(s,a)[0])
def put(a,b,why):
 assert a>=0x11e12cd0 and a+len(b)<=0x11e13038
 change(a,bytes(len(b)),b,why)
G=0x11e12cd0
# Same 4000x2688 source. Remove 206 rows on either side of the
# full-height IMP window, keeping both margins, input width and Bayer parity.
# Replace the five 4K rows, without modifying the other video groups.
geo=bytearray(get(0x11e188d0,320))
for off,was,new in [(0x78,(3992,2660),(3992,2248)),(0x8c,(4,2),(4,208)),(0xa0,(3988,2656),(3988,2244)),(0xdc,(3992,1330),(3992,1124))]:
 for j in range(off,off+20,4):
  assert struct.unpack_from('<HH',geo,j)==was
  struct.pack_into('<HH',geo,j,*new)
put(G,geo,'16x9 IMP geometry')
# At these three branches the Guard test has passed, APSR and LR are
# already saved in the calling stub. wide_kind checks the WIDE cookie and target.
for i,(a,reg,old,ret) in enumerate([(0x11e18660,'r0',0x11e18bf0,0x11e18668),(0x11e186ac,'r4',0x11e18c18,0x11e186b4),(0x11e186f8,'r6',0x11e18c40,0x11e18700)]):
 start=G+320+i*64
 code=asm(start,f"""
 push.w {{r0,r1,r2,r3,r12,lr}}
 bl 0x11e129bc
 cmp r0,#6
 pop.w {{r0,r1,r2,r3,r12,lr}}
 beq use169
 b.w {old:#x}
 use169:
 ldr {reg},={G:#x}
 b.w {ret:#x}
 """)
 assert len(code)<=64
 put(start,code,'descriptor selector '+reg)
 change(a,asm(a,f'b.w {old:#x}'),asm(a,f'b.w {start:#x}'),'Guard branch '+reg)
# Undo the generic AFN interception rather than cropping twice.
a=0x10127c8e
original=bytes.fromhex('2de9fc5f03465c1edde90c7c')
assert (D.parent/'sd-menu-xv/out/EG1630XV.BIN').read_bytes()[a-base:a-base+12]==original
change(a,bytes.fromhex('dff804f000bf1521e11100bf'),original,'stock affine stage')
a=0x11e1a320
start=G+512
code=asm(start,"""
 add.w r3,r4,#0x1000
 ldr.w r3,[r3,#0x68c]
 cmp r3,#5
 beq done
 cmp r3,#6
 beq done
 ldr.w r3,[r4,#0xa9c]
 done:
 b.w 0x11e1a324
""")
put(start,code,'check full selection rather than 25p base mode')
change(a,asm(a,'ldr.w r3,[r4,#0xa9c]'),asm(a,f'b.w {start:#x}'),'active menu row')
change(0x11e1e287,b'OG\0',b'ON\0','neutral active marker')
change(0x11e1fb9c,b'XX 2160 30P',b'XY 2160 30P','build')
buf+=struct.pack('>H',crc(buf))
assert not crc(buf) and len(buf)==len(src)
(D/'out/EG1630XY.BIN').write_bytes(buf)
(D/'report/build.json').write_text(json.dumps(dict(sha=sha(buf),parent=sha(src),changes=edits,physical=False),indent=1))
print(sha(buf))
shutil.copytree(XX/'kit',D/'kit',dirs_exist_ok=True)
from menu_two import prepare
prepare()
