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
 assert (a>=0x11e13038 or expected is not None) and prev==src[i:i+len(b)]==(bytes.fromhex(expected) if expected else bytes(len(b))),(hex(a),prev[:12].hex(),b[:12].hex())
 edits.append(dict(site=hex(a),old=prev.hex(),new=b.hex(),name=tag))
 body[i:i+len(b)]=b
 return len(b)
regions={'source':(0x11e131f0,0x11e13438),'panel':(0x11e17320,0x11e17784),'capture':(0x11e16020,0x11e1623c),'osd':(0x11e15880,0x11e15a48),'lock':(0x11e13340,0x11e13400),'unlock':(0x11e13400,0x11e13438),'transfer':(0x11e17500,0x11e17700),'valid':(0x11e17700,0x11e17784)}
regions.update(tap=(0x11e1374c,0x11e13838),extra=(0x11e17ea0,0x11e180a0),tile=(0x11e15628,0x11e15778),button=(0x11e16104,0x11e1623c),event=(0x11e1595c,0x11e15a48))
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
  assert len(bb)<=end-a and (k!='panel' or len(bb)<=0x1e0) and (k!='source' or len(bb)<=0x150)
  put(a,bb,k)
 assert elf.symbols['capture']==regions['capture'][0]+1 and elf.symbols['transfer']==regions['transfer'][0]+1
# Grow and zero the owner's private allocation before publication.
put(0x11e1a4f4,'movw r0,#0x16a0','allocate state and 32-byte disabled control','4ff4b450')
put(0x11e1a506,'movw r1,#0x16a0','clear entire extended state','4ff4b451')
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
put(0x11e147dc,struct.pack('<I',0x314d5850),'XM ABI marker')
for slot,pc,oldptr,phase in [(0x11388028,0x11e147e0,0x1053d69f,0),(0x1138802c,0x11e14840,0x1053d6a5,1)]:
 n=put(pc,f'''
 cmp r1,#0
 beq stock
 push {{r2,r3}}
 ldr r2,[r1]
 cmp r2,#32
 bne other
 ldr r2,[r1,#12]
 movw r3,#0xfeeb
 cmp r2,r3
 bne other
 pop {{r2,r3}}
 movs r0,#{phase}
 b.w 0x11e17500
 other:
 pop {{r2,r3}}
 stock:
 ldr.w pc,={oldptr}
 ''','FEEB transport / keep native fallback')
 assert n<96
 put(slot,struct.pack('<I',pc|1),'PTP 94ff handler',struct.pack('<I',oldptr).hex())
put(0x11e1fb9c,b'XM 2160 30P','OG30 indicator',b'XJ 2160 30P'.hex())
exec((D/'hooks.py').read_text())
body+=struct.pack('>H',crc(body))
assert not crc(body) and len(body)==len(src)
undo=bytearray(body[:-2])
for e in edits:
 a=int(e['site'],16)-BASE
 b=bytes.fromhex(e['old']);undo[a:a+len(b)]=b
assert undo==src[:-2]
out=D/'out';fw=out/'EG1630XM.BIN'
fw.write_bytes(body)
m.update(sha256=sha(body),source=sha(src),edits=edits,camera_verified=False,crc16=0)
fw.with_suffix('.json').write_text(json.dumps(m,indent=2))
for k in ('MOD01.Z50','OG30.LAB'):(out/k).write_bytes((old.parent/k).read_bytes())
print(sha(body))


gcc.APPS['playdebug']=([D/'module.c'],'debug_main','PLAYDBG')
app,detail=gcc.build_app('playdebug')
(out/'PLAYDBG.NKA').write_bytes(app)
(out/'MOD06.Z50').write_bytes((D/'MOD06.Z50').read_bytes().rstrip()+b'\n')
print(detail)


