from pathlib import Path
import hashlib,struct,json,sys,binascii,tempfile,re
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
D=Path(__file__).resolve().parent
import os
BASE_WS=Path(os.environ.get('Z50_WORKSPACE',str(D.parent/'ws'))).resolve()
WORK=BASE_WS/'open+lut'
P=WORK
B=0x10020000
S=0x11e10000
sys.path.insert(0,str(P.parent/'emulator/tools'))
import build_nka as gcc
sha=lambda b:hashlib.sha256(b).hexdigest()
crc=lambda b:binascii.crc_hqx(b,0)
fw=(P/'sd-menu-xy/out/EG1630XY.BIN').read_bytes()
assert __debug__ and sha(fw)=='3afa14da5ef0549a291166531ad76f8277d3613b302da93d04c57850c60ca6a5' and not crc(fw)
script="""SECTIONS {
 .xz 0x11e10000 : { KEEP(*(.entry)) KEEP(*(.text*)) *(.rodata*) }
 .extra : { *(.data*) *(.bss*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}"""
with tempfile.TemporaryDirectory() as tmp:
 elf=gcc.link([D/'xz.c'],script,{},'tile',Path(tmp),'xz',flags=['-mno-unaligned-access','-Oz'])
 assert not (elf.section('.extra') or {}).get('size')
 code=elf.bytes('.xz')
 sym={k:v for k,v in elf.symbols.items() if S<=v<0x11e12000}
assert len(code)<=8192 and sym['tile']==S+1
img=bytearray(fw[:-2])
changes=[]
def patch(addr,old,new):
 i=addr-B
 assert len(old)==len(new) and img[i:i+len(old)]==fw[i:i+len(old)]==old,(hex(addr),img[i:i+len(old)].hex(),old.hex(),new.hex())
 img[i:i+len(old)]=new
 changes.append([hex(addr),len(new)])
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def asm(a,s):return bytes(ks.asm(s,a)[0])
patch(S,bytes(len(code)),code)
for a,t,n in [(0x11e16f0c,0x11e1c8bc,'tile'),(0x11e16e8a,0x11e1c8bc,'tile'),(0x11e1cdd8,0x11e1f8f4,'resume')]:
 patch(a,asm(a,'bl '+hex(t)),asm(a,'bl '+hex(sym[n]-1)))
a=0x11e1e846
patch(a,asm(a,'ldr.w r4,[r7,#0x660];cbnz r4,0x11e1e860;ldr.w sb,[pc,#0x138]'),asm(a,'mov r0,r7;bl '+hex(sym['current']-1)+';mov r4,r0;b 0x11e1e860'))
a=0x11e1e95e
patch(a,asm(a,'ldr r4,[pc,#0x3c];mov r2,r6;add r1,sp,#0x6c;blx r4'),asm(a,'mov r2,r6;add r1,sp,#0x6c;bl '+hex(sym['seed']-1)))
patch(0x11e1fb9c,b'XY 2160 30P',b'XZ 2160 30P')
# YA hooks. Both sites are in the original XZ live-picker loop.
def inject(a,b,assembly):
 old=fw[a-B:b-B]
 stub=asm(a,assembly)
 assert len(stub)<=len(old) and (len(old)-len(stub))%2==0
 patch(a,old,stub+asm(a,'nop')*((len(old)-len(stub))//2))
inject(0x11e1cea8,0x11e1ced6,'mov r0,r4; mov r1,r6; ldr r2,[sp,#0x48]; ldr r3,[sp,#0x20]; bl '+hex(sym['poll_isp']-1)+'; mov sl,r0; cmp r0,#129; beq 0x11e1cfb0')
assert img[0x11e1ceb8-B:0x11e1ceba-B]==bytes.fromhex('7ad0')
inject(0x11e1cf90,0x11e1cf9c,'mov r0,r4; mov r1,sl; bl '+hex(sym['poll_keys']-1))
for a,old,new in [(0x11e1dfac,b' WAIT ISP4   UP A/B   OK SET',b' YA LOADING ISP  MENU CANCEL'),(0x11e1df90,b' ISP4  UP A/B  OK SET  MENU',b' YA ISP READY  UP AB OK SET')]:
 patch(a,old,new.ljust(len(old)))
img+=struct.pack('>H',crc(img))
assert not crc(img) and len(img)==len(fw)
(D/'out/EG1630XZ.BIN').write_bytes(img)
p=D/'xx_lab.py'
p.write_text(re.sub("build.EXPECTED='[0-9a-f]+'","build.EXPECTED='"+sha(img)+"'",p.read_text(),count=1))
report=dict(parent=sha(fw),sha=sha(img),code=len(code),crc=crc(img),patches=changes,symbols=sym)
(D/'report/build.json').write_text(json.dumps(report,indent=2))
print(report)
