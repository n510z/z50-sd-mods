# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import hashlib,struct,json,binascii,sys,tempfile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WZ=HERE.parent/'sd-menu-wz'
SOURCE=HERE.parent/'sd-menu-xb/out/EG1630XB.BIN'
FW=HERE/'out/EG1630XD.BIN'
BASE=0x10020000
XB='1b2bdc2cb2ead4b8c956f18f5e6aeb47c71e2fddcfb2fc2c743d8f3ccaf89dfb'
def sha(b):return hashlib.sha256(b).hexdigest()
def build():
 if not __debug__:raise RuntimeError('Enable assertions')
 src=SOURCE.read_bytes()
 assert sha(src)==XB and binascii.crc_hqx(src,0)==0
 body=bytearray(src[:-2])
 edits=[]
 ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
 def asm(at,code):
    return bytes(ks.asm(code,at)[0])
 def patch(at,old,new,tag):
    i=at-BASE
    old=bytes.fromhex(old)
    if isinstance(new,str):new=asm(at,new)
    assert len(old)==len(new) and body[i:i+len(old)]==old,(hex(at),old.hex(),new.hex(),body[i:i+len(old)].hex())
    body[i:i+len(old)]=new
    edits.append(dict(site=hex(at),old=old.hex(),new=new.hex(),name=tag))
 def append(code):
    body.extend(bytes(-len(body)%4))
    a=BASE+len(body)
    body.extend(asm(a,code))
    return a
 def hook(at,old,code,tag):
    ptr=append(code)
    j=bytes.fromhex('00bf' if at&2 else '')+bytes.fromhex('dff800f0')+struct.pack('<I',ptr|1)
    patch(at,old,j+bytes.fromhex('00bf')*((len(old)//2-len(j))//2),tag)
 sys.path.insert(0,str(ROOT/'emulator/tools'))
 import build_nka as gcc
 names=['badge','row30','resume_photo']
 with tempfile.TemporaryDirectory() as td:
    elf=gcc.link([HERE/'xd.c'],gcc.LOADER_LD,{'BASE':hex(BASE+len(body))},names[0],Path(td),'xd',
        flags=['-mno-unaligned-access',*['-Wl,-u,'+k for k in names]])
    assert not any((elf.section(k) or {}).get('size') for k in ('.data','.bss'))
    assert elf.section('.text')['addr']==BASE+len(body)
    sy={n:elf.symbols[n] for n in names}
    body.extend(elf.bytes('.text'))
 def call(n):return 'bl %#x'%(sy[n]&~1)
 # Both real modes, never the intermediate switch states. r5 doubles as
 # WORK=1 at launch, so a photo launch must explicitly set it to one.
 patch(0x11e19732,'73b1','nop','photo base Picture Control')
 for at,old in [(0x11e1eee8,'3fd1'),(0x11e1ea46,'efd1'),(0x11e1ea56,'e7d1'),(0x11e1ea98,'01d1'),
                 (0x11e1e9f0,'07d1'),(0x11e1e798,'0ad1'),(0x11e1e7ea,'40f0c380'),(0x11e1ec92,'02d1')]:
    bb=bytearray.fromhex(old)
    if len(bb)==2: bb[1]=0xd8
    if len(bb)==4:
        # Thumb-2 B<cond>.W T3, preserve S/J/imm and change only cond.
        hw,lo=struct.unpack('<HH',bb)
        assert (hw>>6)&15==1
        bb=struct.pack('<HH',(hw & ~0x3c0)|(8<<6),lo)
    patch(at,old,bb,'accept mode 0/1')
 # Redirect the unused WORK store via a stub without clobbering r3.
 a=append('movs r5,#1; str.w r5,[r4,#0x360]; bx lr')
 patch(0x11e1ef2c,'c4f86053','bl %#x'%a,'start single worker')
 patch(0x11e1cdd8,'fcf78cfb',call('resume_photo'),'photo post-menu refresh')
 patch(0x11e16de8,'fcf706fe',call('badge'),'status label')
 patch(0x11e16d82,'fcf739fe',call('badge'),'remove label')
 patch(0x11e16e0c,'a020','movs r0,#32','refresh dirty LCD rows')
 # At 30/1.001 there is no Guard override. Never leave a 3840 row
 # paired with the 3216 width from the active sensor hooks.
 patch(0x11e1456c,'05f080f807f044fb',call('row30')+'; nop; nop','OG30 row')
 # Same physical pool, 48*0xc6cc00=0x25464000 for 2160. Never
 # request 48 slots for tall mode, or override a smaller request.
 a=append('''
    cmp r1,#60
    bne resume
    ldrb r4,[r7]
    cmp r4,#2
    bne resume
    push {r0,r2,r3,lr}
    ldr r2,=0xd038eae4
    ldr r2,[r2]
    ldr r3,=0x52353247
    movs r1,#40
    cmp r2,r3
    beq done
    bl %#x
    movs r1,#40
    cmp r0,#30
    it eq
    moveq r1,#48
 done:
    pop.w {r0,r2,r3,lr}
 resume:
    ldr r0,=0xc261ef24
    b.w 0x11e1849a
 '''%(sy['row30']&~1))
 patch(0x11e18486,'3c2903d13c78022c00d128214ef62470ccf26120','b.w %#x'%a+'; nop'*8,'OG30 ring')
 hook(0x100b2e42,'b0f5706fb146a04606d0','''
    mov r9,r6
    mov r8,r4
    cmp.w r0,#3840
    beq wide
    cmp.w r0,#3216
    beq normal
    ldr.w pc,=0x100b2e4d
 wide:
    ldrh r0,[r5,#12]
    cmp.w r0,#2560
    beq uhd
 normal:
    ldr.w pc,=0x100b2e5b
 uhd:
    ldr.w pc,=0x100b2e63
 ''','STOP descriptor class')
 hook(0x100b2f56,'b1f5f06f02d0b1f5706f01d0','''
    cmp.w r1,#3840
    beq uhd
    cmp.w r1,#3216
    bne other
    ldrh.w r1,[r8,#12]
    cmp.w r1,#2160
    beq uhd
 other:
    ldr.w pc,=0x100b2f63
 uhd:
    ldr.w pc,=0x100b2f67
 ''','STOP output class')
 # The live 16:9 -> 3:2 override is sensor specific. A latched OG
 # selection must not expand a 404-line player rectangle by itself.
 a=append('''
    ldr r0,=0xc18fae0c
    ldrb r0,[r0]
    cmp r0,#5
    bne skip
    movs r0,#0
    b.w 0x11e15f62
 skip:
    b.w 0x11e15f6e
 ''')
 patch(0x11e15f5a,'40f20000c0f20000','b.w %#x; nop; nop'%a,'live rectangle sensor check')
 # Trust actual registered full-height decoder surfaces over stale 2160
 # metadata. Leave the S134 pitch/UV logic for ordinary 3216 intact.
 a=append('''
    ldr r1,[sp,#0x2c]
    cmp.w r1,#2160
    bne original
    ldr r1,[sp,#0x28]
    cmp.w r1,#3216
    beq slots
    cmp.w r1,#3840
    bne original
 slots:
    ldr r2,=0xc1f7684c
    ldr r3,[r2]
    ldr r1,[r2,#4]
    subs r1,r1,r3
    cmp.w r1,#0xe10000
    bne original
    ldr r1,[r2,#40]
    cbnz r1,original
    ldr r1,[sp,#0x20]
    movs r3,#10
 scan:
    ldr ip,[r2],#4
    cmp r1,ip
    beq tall
    subs r3,#1
    bne scan
 original:
    ldr.w pc,=0x11e15fd1
 tall:
    mov.w r0,#3840
    str r0,[sp,#0x28]
    mov.w r0,#2560
    str r0,[sp,#0x2c]
    b original
 ''')
 patch(0x104f442c,'d15fe111',struct.pack('<I',a|1),'match screen to registered DPB')
 # Use the native full-resolution scaler input. Select an inset 3:2
 # rectangle only for OG25 on a complete square-pixel 720 x 480 display.
 # R4=input; fifth argument = output, 24 bytes, exactly as at 104b4294.
 a=append("""
    mov.w r8,#1
    ldr r6,[r4]
    cmp r6,#1
    bne stock
    ldr r6,[r4,#8]
    cbnz r6,stock
    ldr r6,[r4,#12]
    ldr r7,=0x01e002d0
    cmp r6,r7
    bne stock
    ldrh r6,[r4,#16]
    ldrh r7,[r4,#18]
    cmp r6,r7
    bne stock
    cbz r6,stock
    ldr r5,[sp,#24]
    ldr r6,[r4]
    str r6,[r5]
    ldr r6,[r4,#16]
    ldr r7,[r4,#20]
    str r6,[r5,#16]
    str r7,[r5,#20]
    ldr r6,=0x01800240
    str r6,[r5,#4]
    ldr r6,=0x00300048
    str r6,[r5,#8]
    ldr r6,=0x01b00288
    str r6,[r5,#12]
    pop.w {r4,r5,r6,r7,r8,pc}
 stock:
    b.w 0x11e1f7e4
 """)
 patch(0x11e1f7e0,'4ff00108','b.w %#x'%a,'OG25 LCD full image 576 x 384')
 # Scope to exact OG30 record after the row check above. Cap only the
 # two known higher rate pairs; leave the low rate and unknown rows intact.
 a=append("""
    ldr r0,[r4,#20]
    ldr r1,[r4,#24]
    ldr r2,=180000000
    cmp r0,r2
    bne normal
    ldr r2,=150000000
    cmp r1,r2
    bne done
    ldr r0,=120000000
    ldr r1,=100000000
    b save
 normal:
    ldr r2,=144000000
    cmp r0,r2
    bne done
    ldr r2,=120000000
    cmp r1,r2
    bne done
    ldr r0,=96000000
    ldr r1,=80000000
 save:
    str r0,[r4,#20]
    str r1,[r4,#24]
 done:
    ldr r3,=0x08700c90
    b.w 0x11e14554
 """)
 patch(0x11e14578,'054bebe7','b.w %#x'%a,'OG30 rate pairs')
 body.extend(bytes(-len(body)%4))
 body.extend(struct.pack('>H',binascii.crc_hqx(body,0)))
 print('free',hex(0x11e20000-BASE-len(body)),sy)
 assert BASE+len(body)<0x11e20000 and binascii.crc_hqx(body,0)==0
 restored=body[:len(src)-2]
 for e in edits:
    i=int(e['site'],16)-BASE
    restored[i:i+len(e['old'])//2]=bytes.fromhex(e['old'])
 assert restored==src[:-2]
 symbols=json.loads((WZ/'out/EG1630WZ.json').read_text())['symbols']|sy
 meta=dict(sha256=sha(body),xb_sha256=XB,length=len(body),symbols=symbols,usb=hex(struct.unpack_from('<I',body,0x11387ff0-BASE)[0]),edits=edits,camera_verified=False,crc16=0)
 # Verify actual destinations, including the previously untested mode>1 path.
 import capstone
 cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
 for e in edits:
    if e['name']!='accept mode 0/1':continue
    at=int(e['site'],16)
    old,new=[next(cs.disasm(bytes.fromhex(e[k]),at)) for k in ('old','new')]
    assert old.op_str==new.op_str and new.mnemonic.split('.')[0]=='bhi',(old,new)
 FW.write_bytes(body)
 FW.with_suffix('.json').write_text(json.dumps(meta,indent=2))
 print(meta['sha256'],len(body))
if __name__=='__main__':build()
