from pathlib import Path
import hashlib,struct,json,sys,binascii,tempfile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
D=Path(__file__).resolve().parent
P=D.parent
B=0x10020000
S=0x11e12a80
sys.path.insert(0,str(P.parent/'emulator/tools'))
import build_nka as gcc
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
fw=(P/'sd-menu-xw/out/EG1630XW.BIN').read_bytes()
assert __debug__ and sha(fw)=='0eafa924c0f864bb75d4ae55e071b930a4cf78a0e4b6b05c7d93e30a507964f7' and not crc(fw)
script='''SECTIONS {
 .xx 0x11e12a80 : { KEEP(*(.entry)) KEEP(*(.text*)) *(.rodata*) }
 .extra : { *(.data*) *(.bss*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}'''
with tempfile.TemporaryDirectory() as tmp:
 elf=gcc.link([D/'paths.c'],script,{},'list_mod',Path(tmp),'xx',flags=['-mno-unaligned-access','-Oz'])
 assert not (elf.section('.extra') or {}).get('size')
 code=elf.bytes('.xx')
 sym={k:v for k,v in elf.symbols.items() if S<=v<0x11e13038}
assert len(code)<=0x11e13038-S and sym['list_mod']==S+1
img=bytearray(fw[:-2])
changes=[]
def patch(addr,old,new):
 i=addr-B
 assert len(old)==len(new) and img[i:i+len(old)]==fw[i:i+len(old)]==old
 img[i:i+len(old)]=new
 changes.append([hex(addr),len(new)])
patch(S,bytes(len(code)),code)
for name,orig,sites in [('open_mod',0x102e3647,(0x11e179a0,0x11e17ae8)),('close_mod',0x102e36d3,(0x11e179b8,0x11e17af4))]:
 for site in sites:patch(site,struct.pack('<I',orig),struct.pack('<I',sym[name]))
patch(0x11e1fb9c,b'XW 2160 30P',b'XX 2160 30P')
img+=struct.pack('>H',crc(img))
assert not crc(img) and len(img)==len(fw)
(D/'out/EG1630XX.BIN').write_bytes(img)
# Dendy uses a literal directory service address outside the NKA API.
# Change only that one pointer and the image checksum. Keep the original on PC.
app=bytearray((D/'original/DENDY.NKA').read_bytes())
assert sha(app)=='7b4d714ff7bfe479215209410bbb896e0689e30aa882cfebce00b952d149d7c8'
assert struct.unpack_from('<H',app,34)[0]==crc(app[52:])
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
ptr=lambda addr:bytes(ks.asm('movw r9,#%d;movt r9,#%d'%(addr&65535,addr>>16))[0])
assert app[0x50fa:0x5102]==ptr(0x102e38bb)
app[0x50fa:0x5102]=ptr(sym['list_mod'])
struct.pack_into('<H',app,34,crc(app[52:]))
(D/'out/DENDY.NKA').write_bytes(app)
report=dict(parent=sha(fw),sha=sha(img),code=len(code),crc=crc(img),patches=changes,symbols=sym,dendy=sha(app))
(D/'report/build.json').write_text(json.dumps(report,indent=2))
print(report)
