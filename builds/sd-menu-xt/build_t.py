"""Build XT from the released XS. Reuse three unreachable Z50PLAY routine bodies."""
from pathlib import Path
import binascii,sys,json,hashlib,struct,tempfile
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
B=0x10020000
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
src=(D.parent/'sd-menu-xs/out/EG1630XS.BIN').read_bytes()
assert __debug__ and sha(src)=='4377b567670f1a168b3e82c6386cb91924f502ed3a80cb51406b722450b6d874' and not crc(src)
assert src[0x102c07a8-B:0x102c07b4-B]==bytes.fromhex('474912a80c312bf0c6f808b3')
assert src[0x104f0b2c-B:0x104f0b34-B]==bytes.fromhex('38b5049c0094d0f5')
slots={'window':(0x11e14868,140),'pair':(0x11e15e88,96),'submit':(0x11e1fef0,232)}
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
 elf=gcc.link([D/'xt.S'],script,{},'submit',Path(tmp),'xt')
 assert not (elf.section('.extra') or {}).get('size')
 for k,(a,n) in slots.items():
  code=elf.bytes('.'+k)
  print(k,len(code),n)
  assert len(code)<=n and elf.symbols['paint_pair' if k=='pair' else k]==a+1
  patch(a,k,code,src[a-B:a-B+len(code)])
for a,k,old in [(0x103707ec,'submit','e2b2f7f6a6fa48b1'),(0x10464454,'window','a848fff70afca748')]:
 patch(a,k+' entry',bytes.fromhex('dff800f0')+struct.pack('<I',slots[k][0]|1),bytes.fromhex(old))
patch(0x11e1fb9c,'OG30 indicator',b'XT 2160 30P',b'XS 2160 30P')
body+=struct.pack('>H',crc(body))
assert not crc(body) and len(body)==len(src)
undo=bytearray(body[:-2])
for e in edits:
 i=int(e['address'],16)-B
 undo[i:i+e['size']]=bytes.fromhex(e['before'])
assert undo==src[:-2]
out=D/'out/EG1630XT.BIN'
out.write_bytes(body)
assert out.read_bytes()==body
(D/'report/build.json').write_text(json.dumps(dict(xs=sha(src),sha=sha(body),size=len(body),edits=edits,crc16=crc(body),camera_verified=False),indent=2))
print(sha(body))

