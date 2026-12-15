"""XU is a bounded change to the verified XT image."""
from pathlib import Path
import binascii,sys,json,hashlib,struct,tempfile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
B=0x10020000
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
src=(D.parent/'sd-menu-xt/out/EG1630XT.BIN').read_bytes()
assert __debug__ and sha(src)=='7c2b464adab004fd64d9618711317f897b7d0cf204af2eb925b7bc6e30849e0c' and not crc(src)
assert src[0x10464454-B:0x1046445c-B]==bytes.fromhex('dff800f06948e111')
# XT window, unused tail of paint_pair, obsolete XQ file reader+bridge, unused tail of submit.
slots={'window':(0x11e14868,144),'fill':(0x11e15eb8,48),'letterbox':(0x11e16258,164),'refresh':(0x11e1ffac,72)}
script='SECTIONS {\n'+''.join(' .%s 0x%x : { KEEP(*(.%s)) }\n'%(k,a,k) for k,(a,n) in slots.items())+'''
 .extra : { *(.text*) *(.data*) *(.bss*) *(.rodata*) }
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
 elf=gcc.link([D/'xu.S'],script,{},'window',Path(tmp),'xu')
 assert not (elf.section('.extra') or {}).get('size')
 for k,(a,n) in slots.items():
  code=elf.bytes('.'+k)
  print(k,len(code),n)
  assert len(code)<=n and elf.symbols[k]==a+1
  patch(a,k,code,src[a-B:a-B+len(code)])
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
patch(0x11e16e0e,'interleaved badge refresh',bytes(ks.asm('b.w 0x11e1ffac',0x11e16e0e)[0]),bytes.fromhex('9847b3e7'))
patch(0x11e1fb9c,'OG30 indicator',b'XU 2160 30P',b'XT 2160 30P')
body+=struct.pack('>H',crc(body))
assert not crc(body) and len(body)==len(src)
undo=bytearray(body[:-2])
for e in edits:
 i=int(e['address'],16)-B
 undo[i:i+e['size']]=bytes.fromhex(e['before'])
assert undo==src[:-2]
out=D/'out/EG1630XU.BIN'
out.write_bytes(body)
assert out.read_bytes()==body
(D/'report/build.json').write_text(json.dumps(dict(xt=sha(src),sha=sha(body),size=len(body),edits=edits,crc16=crc(body),camera_verified=False),indent=2))
print(sha(body))
