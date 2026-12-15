"""XV is a bounded change to the verified XU image."""
from pathlib import Path
import binascii,sys,json,hashlib,struct,tempfile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
B=0x10020000
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
src=(D.parent/'sd-menu-xu/out/EG1630XU.BIN').read_bytes()
assert __debug__ and sha(src)=='2c62a00f36a1eb28b082066c68b51ee7305eb22ea6378640df0336cce174ac83' and not crc(src)
assert src[0x10464454-B:0x1046445c-B]==bytes.fromhex('dff800f06948e111')
script='''SECTIONS {
 .xv 0x11e12000 : { KEEP(*(.entry)) KEEP(*(.text*)) *(.rodata*) }
 .extra : { *(.data*) *(.bss*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}'''
body=bytearray(src[:-2])
edits=[]
def patch(a,title,data,expected):
 i=a-B
 assert body[i:i+len(data)]==src[i:i+len(data)]==expected
 assert all(a+len(data)<=int(e['address'],16) or a>=int(e['address'],16)+e['size'] for e in edits)
 edits.append(dict(address=hex(a),size=len(data),name=title,before=expected.hex(),after=data.hex()))
 body[i:i+len(data)]=data
with tempfile.TemporaryDirectory() as tmp:
 elf=gcc.link([D/'switch.S',D/'switch.c'],script,{},'preflight',Path(tmp),'xv',flags=['-mno-unaligned-access','-Oz'])
 assert not (elf.section('.extra') or {}).get('size')
 code=elf.bytes('.xv')
 assert len(code)<=4096
 print('code',len(code))
 patch(0x11e12000,'XV switch worker',code,bytes(len(code)))
 symbols={k:a for k,a in elf.symbols.items() if 0x11e12000<=a<0x11e13000}
 (D/'report/symbols.json').write_text(json.dumps(symbols,indent=2))
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
for a,name,old in [(0x11e144d2,'preflight','07f01ffb'),(0x11e14478,'select_mode','04f08abe'),(0x11e145c4,'tick','70b50446'),(0x11e174b4,'gate','35460096'),(0x11e1ffac,'pause_worker','60b40546')]:
 cmd='bl ' if name=='preflight' else 'b.w '
 patch(a,name,bytes(ks.asm(cmd+hex(symbols[name]&~1),a)[0]),bytes.fromhex(old))
patch(0x11e1ff68,'OSD follows confirmed state',bytes.fromhex('00bf'),bytes.fromhex('22b9'))
patch(0x11e1fee4,'Only show error on retry',b'OG RETRY   ',b'OG30 WAIT  ')
for a in (0x11e1ffa0,):
 patch(a,'consistent OSD state',struct.pack('<I',symbols['rate']),struct.pack('<I',0x11e1bbfd))
patch(0x11e1fb9c,'OG30 indicator',b'XV 2160 30P',b'XU 2160 30P')
body+=struct.pack('>H',crc(body))
assert not crc(body) and len(body)==len(src)
undo=bytearray(body[:-2])
for e in edits:
 i=int(e['address'],16)-B
 undo[i:i+e['size']]=bytes.fromhex(e['before'])
assert undo==src[:-2]
out=D/'out/EG1630XV.BIN'
out.write_bytes(body)
assert out.read_bytes()==body
(D/'report/build.json').write_text(json.dumps(dict(xu=sha(src),sha=sha(body),size=len(body),edits=edits,crc16=crc(body),camera_verified=False),indent=2))
print(sha(body))
