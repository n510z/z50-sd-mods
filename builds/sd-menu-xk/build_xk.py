from pathlib import Path
import hashlib,struct,json,binascii,sys,tempfile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
BASE=0x10020000
old=D.parent/'sd-menu-xj/out/EG1630XJ.BIN'
src=old.read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
crc=lambda x:binascii.crc_hqx(x,0)
assert __debug__ and not crc(src) and sha(src)=='baaeacafe75632b23305b83927194722316e9a09e7ac4702e38f27e47537447e'
m=json.loads(old.with_suffix('.json').read_bytes())
body=bytearray(src[:-2]); edits=[]
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def put(a,b,tag,expected=None):
 if isinstance(b,str):b=bytes(ks.asm(b,a)[0])
 i=a-BASE
 prev=bytes(body[i:i+len(b)])
 assert a>=0x11e13038 and prev==src[i:i+len(b)]==(bytes.fromhex(expected) if expected else bytes(len(b))),(hex(a),prev[:12].hex(),b[:12].hex())
 edits.append(dict(site=hex(a),old=prev.hex(),new=b.hex(),name=tag))
 body[i:i+len(b)]=b
 return len(b)
regions={'source':(0x11e131f0,0x11e13438),'panel':(0x11e17320,0x11e17784),'capture':(0x11e16020,0x11e1623c),'read':(0x11e15880,0x11e15a48)}
script='SECTIONS {\n'+''.join(' .xk_%s 0x%x : { KEEP(*(.xk_%s)) }\n'%(k,a,k) for k,(a,b) in regions.items())+'''
 .extra : { *(.text*) *(.data*) *(.bss*) *(.rodata*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}'''
with tempfile.TemporaryDirectory() as td:
 elf=gcc.link([D/'play.c'],script,{},'capture',Path(td),'probe',flags=['-mno-unaligned-access'])
 print(elf.section('.extra'),[(k,hex(x)) for k,x in elf.symbols.items() if x>=0x11e00000][:15]);print([len(elf.bytes('.xk_'+k)) for k in regions]);assert not (elf.section('.extra') or {}).get('size')
 for k,(a,end) in regions.items():
  bb=elf.bytes('.xk_'+k)
  print(k,len(bb),end-a)
  assert len(bb)<=end-a
  put(a,bb,k)
 assert elf.symbols['capture']==regions['capture'][0]+1 and elf.symbols['read_page']==regions['read'][0]+1
# Grow and zero the owner's private allocation before publication.
put(0x11e1a4f4,'mov.w r0,#0x6000','allocate state and playback snapshot','4ff4b450')
put(0x11e1a506,'mov.w r1,#0x6000','clear entire extended state','4ff4b451')
put(0x11e1a530,'b.w 0x11e155d8','initialize before publishing','c5f8f44e')
put(0x11e155d8,'''
 ldr r0,=0x314b5850
 add.w r1,r4,#0x1600
 str r0,[r1,#0x80]
 str.w r4,[r5,#0xef4]
 b.w 0x11e1a534
''','allocation marker')
put(0x11e15fe6,'b.w 0x11e15610','observe after Y and UV setup','44f2314c')
put(0x11e15610,'''
 push.w {r0,r1,r2,r3,ip,lr}
 add r0,sp,#0x38
 bl 0x11e16020
 pop.w {r0,r1,r2,r3,ip,lr}
 movw ip,#0x4431
 b.w 0x11e15fea
''','observe OG25 before Nikon scaler')
put(0x11e19268,'b.w 0x11e15648','read-only snapshot pages','072d01d8')
n=put(0x11e15648,'''
 cmp r5,#7
 bls first
 cmp.w r5,#0x4000
 blo normal
 sub.w r0,r5,#0x4000
 add r1,sp,#0x28
 bl 0x11e15880
 cmp r0,#0
 bne ok
 movs r0,#0
 str r0,[sp,#0x28]
 str r0,[sp,#0x2c]
 str r0,[sp,#0x30]
 str r0,[sp,#0x34]
 b.w 0x11e1f4ec
 ok:
 b.w 0x11e1f4f2
 normal:
 b.w 0x11e19270
 first:
 b.w 0x11e1f50c
''','USB immutable 16-byte response, no arbitrary address')
assert 0x11e15648+n<=0x11e15778
put(0x11e1fb9c,b'XK 2160 30P','OG30 indicator',b'XJ 2160 30P'.hex())
body+=struct.pack('>H',crc(body))
assert not crc(body) and len(body)==len(src)
undo=bytearray(body[:-2])
for e in edits:
 a=int(e['site'],16)-BASE
 b=bytes.fromhex(e['old']);undo[a:a+len(b)]=b
assert undo==src[:-2]
out=D/'out';fw=out/'EG1630XK.BIN'
fw.write_bytes(body)
m.update(sha256=sha(body),source=sha(src),edits=edits,camera_verified=False,crc16=0)
fw.with_suffix('.json').write_text(json.dumps(m,indent=2))
for k in ('MOD01.Z50','OG30.LAB'):(out/k).write_bytes((old.parent/k).read_bytes())
print(sha(body))

