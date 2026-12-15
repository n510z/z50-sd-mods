"""XW = XV + a second WIDE profile.

mode 5  OG25:72/60  "OG 4096x2304 TAG"    whole 3:2 sensor in 4096x2304 (as XF..XV), MOV tkhd display width 3456 (PAR 27/32)
mode 6  OG25:72/61  "16x9 4096x2304 25p"  centred 16:9 band of the same IMP image, square pixels (WI AFN source height 2243)
Both share the camera-tested XF movie geometry; only the WI sampling table (mode 6) and the MOV header (mode 5) differ.
"""
from pathlib import Path
import binascii,sys,json,hashlib,struct,tempfile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
B=0x10020000
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
XV='21ed5c0da109b8f96146d16ab36eb1ff5f60cabb2d42b1a45ae682f724034372'
src=(D.parent/'sd-menu-xv/out/EG1630XV.BIN').read_bytes()
assert __debug__ and sha(src)==XV and not crc(src)
script='''SECTIONS {
 .xw 0x11e12000 : { KEEP(*(.entry)) KEEP(*(.text*)) *(.rodata*) }
 .extra : { *(.data*) *(.bss*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}'''
body=bytearray(src[:-2])
edits=[]
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def patch(a,title,data,expected=None):
 i=a-B
 old=bytes(src[i:i+len(data)])
 assert body[i:i+len(data)]==old and (expected is None or old==expected),(title,old.hex())
 assert all(a+len(data)<=int(e['address'],16) or a>=int(e['address'],16)+e['size'] for e in edits),title
 edits.append(dict(address=hex(a),size=len(data),name=title,before=old.hex(),after=data.hex()))
 body[i:i+len(data)]=data
def target(a):
 i=next(md.disasm(src[a-B:a-B+4],a))
 assert i.mnemonic in('b.w','bl'),(hex(a),i.mnemonic)
 return i.mnemonic,int(i.op_str.lstrip('#'),16)
# 1. Worker and stubs, linked where XV keeps its worker (zero up to 0x11e13038).
OLD=2096
assert not any(src[0x11e12000+OLD-B:0x11e13038-B]) and src[0x11e13038-B]
with tempfile.TemporaryDirectory() as tmp:
 elf=gcc.link([D/'switch.S',D/'switch.c'],script,{},'preflight',Path(tmp),'xw',flags=['-mno-unaligned-access','-Oz'])
 assert not (elf.section('.extra') or {}).get('size')
 code=elf.bytes('.xw')
 sym={k:a for k,a in elf.symbols.items() if 0x11e12000<=a<0x11e13038}
assert len(code)<=0x1038,len(code)
print('code',len(code))
patch(0x11e12000,'XW worker and WIDE stubs',code+bytes(max(0,OLD-len(code))))
(D/'report/symbols.json').write_text(json.dumps({k:hex(v) for k,v in sym.items()},indent=2))
fn=lambda n:sym[n]&~1
# 2. XV sites, re-pointed to the relinked worker (same instructions, new addresses).
xv=json.loads((D.parent/'sd-menu-xv/report/symbols.json').read_text())
for a,name in [(0x11e144d2,'preflight'),(0x11e14478,'select_mode'),(0x11e145c4,'tick'),(0x11e174b4,'gate'),(0x11e1ffac,'pause_worker')]:
 op,t=target(a)
 assert t==xv[name]&~1,(name,hex(t))
 patch(a,'XV '+name,bytes(ks.asm(op+' '+hex(fn(name)),a)[0]))
assert struct.unpack_from('<I',src,0x11e1ffa0-B)[0]==xv['rate']
patch(0x11e1ffa0,'XV rate pointer',struct.pack('<I',sym['rate']))
# 3. XF WIDE sites: same places, stubs that also accept mode 6.
XF={0x11e13fc4:('mod01',0x11e18844),0x11e14b5e:('sd_apply',0x11e18874),0x11e14404:('route',0x11e18888),
    0x11e14464:('commit',0x11e18898),0x11e153ac:('frame',0x11e188c0),0x11e1fa2a:('badge',0x11e18d60)}
# The XF badge stub was retargeted by XQ to the display routine 0x11e155f0; XW keeps that continuation.
assert target(0x11e18d70)==('b.w',0x11e155f0)
for a,(name,old) in XF.items():
 assert target(a)==('b.w',old),(name,target(a))
 patch(a,'XF '+name+' -> XW',bytes(ks.asm('b.w '+hex(fn(name)),a)[0]))
# 4. Far sites (outside the +-16 MiB Thumb branch range): ldr.w pc,[pc,#4]; nop; .word stub; nop.
def far(a,name,expected,resume):
 assert a%4==2 and len(expected)==12 and resume==a+12
 # No branch elsewhere in the function may land inside the replaced instructions.
 lo,hi=a+2,a+12
 for start in (a-0x600,):
  for i in md.disasm(src[start-B:a+0x600-B],start):
   if i.mnemonic.startswith(('b','cb')) and i.op_str.startswith('#'):
    t=int(i.op_str.split('#')[-1],16)
    assert not lo<=t<hi,(name,hex(i.address),i.mnemonic,i.op_str)
 patch(a,name,bytes.fromhex('dff804f000bf')+struct.pack('<I',sym[name])+bytes.fromhex('00bf'),expected)
far(0x10127c8e,'afn_entry',bytes.fromhex('2de9fc5f03465c1edde90c7c'),0x10127c9a)
assert [(i.mnemonic,i.op_str) for i in md.disasm(src[0x102c49be-B:0x102c49ca-B],0x102c49be)]==[('ldr.w','r1, [r4, #0x430]'),('addw','r0, r4, #0x12d'),('bl','#0x10414b00')]
far(0x102c49be,'tkhd_entry',bytes.fromhex('d4f8301404f22d1050f19bf8'),0x102c49ca)
# 5. OG30 badge text keeps the XV wording but names this build.
patch(0x11e1fb9c,'OG30 indicator',b'XW 2160 30P',b'XV 2160 30P')
body+=struct.pack('>H',crc(body))
assert not crc(body) and len(body)==len(src)
undo=bytearray(body[:-2])
for e in edits:
 i=int(e['address'],16)-B
 undo[i:i+e['size']]=bytes.fromhex(e['before'])
assert undo==src[:-2]
out=D/'out/EG1630XW.BIN'
out.write_bytes(body)
assert out.read_bytes()==body
(D/'report/build.json').write_text(json.dumps(dict(xv=XV,sha=sha(body),size=len(body),code=len(code),edits=edits,crc16=crc(body),camera_verified=False),indent=2))
print(sha(body))
