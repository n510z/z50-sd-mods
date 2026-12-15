# SPDX-License-Identifier: GPL-3.0-or-later
"""XB. Extend only Z50 movie playback, preserving the exact XA base and SD ABI."""
from pathlib import Path
import hashlib,struct,json,binascii
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=HERE.parent/'sd-menu-xa/out/EG1630XA.BIN'
FW=HERE/'out/EG1630XB.BIN'
BASE=0x10020000
XA='ad0ffd74a615094bdbf535e1e6acc0f887ef9f33ecd8433c7cbaa1cf08703d4c'
def sha(b):return hashlib.sha256(b).hexdigest()
def build():
 if not __debug__:raise RuntimeError('Enable assertions')
 src=SOURCE.read_bytes()
 assert sha(src)==XA and binascii.crc_hqx(src,0)==0
 body=bytearray(src[:-2])
 edits=[]
 ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
 def hook(name,at,original,code):
    old=bytes.fromhex(original)
    body.extend(bytes(-len(body)%4))
    p=BASE+len(body)
    start=at-BASE
    jump=bytes.fromhex('00bf' if at&2 else '')+bytes.fromhex('dff800f0')+struct.pack('<I',p|1)
    jump+=bytes.fromhex('00bf')*((len(old)-len(jump))//2)
    assert len(old)==len(jump) and body[start:start+len(old)]==old
    blob=bytes(ks.asm(code,p)[0])
    assert blob and not len(blob)%2
    body[start:start+len(old)]=jump
    body.extend(blob)
    edits.append(dict(name=name,site=hex(at),old=old.hex(),new=jump.hex(),target=hex(p),size=len(blob)))
 # Thumbnail / playback information. Keep the actual two halfwords, change only class.
 hook('file_class',0x104b2da2,'b0f5876f14d0b0f5076f','''
    cmp.w r0,#1080
    bne higher
    ldr.w pc,=0x104b2dd3
 higher:
    cmp.w r0,#2160
    beq uhd
    cmp.w r0,#2560
    bne other
    ldrh r1,[r4,#2]
    cmp.w r1,#3840
    beq uhd
 other:
    ldr.w pc,=0x104b2daf
 uhd:
    ldr.w pc,=0x104b2dcf
 ''')
 # Native 3:2 fitting branch. Preserve all stock cases and the S134 3216 fix.
 hook('fit',0x104b428c,'2de9f04190461c46','''
    push.w {r4,r5,r6,r7,r8,lr}
    mov r8,r2
    mov r4,r3
    cmp r2,#0
    bne done
    cmp.w r0,#3840
    bne done
    cmp.w r1,#2560
    bne done
    mov.w r8,#1
 done:
    ldr.w pc,=0x104b4295
 ''')
 hook('play_class',0x104f232a,'b0f5496f024640f67003','''
    cmp.w r0,#3840
    bne original
    cmp.w r1,#2560
    bne original
    movs r0,#0
    bx lr
 original:
    cmp.w r0,#3216
    mov r2,r0
    movw r3,#2160
    ldr.w pc,=0x104f2335
 ''')
 # At the class-0 arm r6 = copied decoder context. The original count and pointers
 # come from pool 2. 104b3312..3394 lays them out in one checked allocation.
 # Verify the aggregate extent for 13 slots before repacking them. Do not change allocator
 # descriptors or the 7-slot resized-output queues. The unused stack word after
 # the native 30-pointer array carries the stride until registration.
 hook('decoder_planes',0x10518998,'634840f67001efe7','''
    ldr r3,=0xc1f6a89c
    ldr r0,[r3]
    cmp.w r0,#3840
    bne regular
    ldr r0,[r3,#4]
    cmp.w r0,#2560
    bne regular
    ldrb r0,[r6,#0x30]
    cmp r0,#13
    bne fail
    ldr r3,=0xc1f69c4c
    ldrb r0,[r3]
    cmp r0,#13
    bne fail
    ldr r1,[r6,#0x34]
    cmp r1,#0
    beq fail
    tst r1,#31
    bne fail
    ldrb.w r0,[r3,#0xa8]
    cmp r0,#1
    bne fail
    ldr r0,[r3,#4]
    cmp r0,r1
    bne fail
    ldr r2,=0x9a3f800
    ldr r0,[r3,#0x54]
    cmp r0,r2
    bne fail
    ldr r0,[r3,#0xa4]
    cmp r0,r2
    bne fail
    adds r1,r1,r2
    bcs fail
    movs r0,#10
    strb r0,[r6,#0x30]
    ldr r3,=0xe10000
    str r3,[sp,#0x78]
    ldr r0,=0x960000
    movw r1,#2560
    ldr.w pc,=0x10518981
 regular:
    ldr r3,=0xbdd800
    str r3,[sp,#0x78]
    ldr r0,=0x7e9000
    movw r1,#2160
    ldr.w pc,=0x10518981
 fail:
    ldr.w pc,=0x105189c5
 ''')
 # Regenerate the player's parallel address list in the same place as 104f1934.
 # The allocator still owns all 13 stock blocks. Clear inactive entries.
 hook('decoder_slots',0x10518a7c,'307e0025a84620b1','''
    ldrb r0,[r6,#0x18]
    movs r5,#0
    mov r8,r5
    cmp r0,#0
    bne other
    ldr.w r8,[sp,#0x78]
    ldr r3,=0xbdd800
    cmp r8,r3
    beq normal
    ldr r1,[r6,#0x34]
    ldr r2,=0xc1f7684c
    movs r3,#10
 loop:
    str r1,[r2],#4
    add r1,r8
    subs r3,#1
    bne loop
    str r3,[r2]
    str r3,[r2,#4]
    str r3,[r2,#8]
 normal:
    ldr.w pc,=0x10518a9f
 other:
    ldr.w pc,=0x10518a85
 ''')
 body.extend(bytes(-len(body)%4))
 body.extend(struct.pack('>H',binascii.crc_hqx(body,0)))
 assert BASE+len(body)<0x11e20000 and binascii.crc_hqx(body,0)==0
 restored=body[:len(src)-2]
 for e in edits:
    i=int(e['site'],16)-BASE
    restored[i:i+len(e['old'])//2]=bytes.fromhex(e['old'])
 assert restored==src[:-2]
 meta=dict(sha256=sha(body),xa_sha256=XA,length=len(body),usb=hex(struct.unpack_from('<I',body,0x11387ff0-BASE)[0]),edits=edits,camera_verified=False,crc16=0)
 FW.write_bytes(body)
 FW.with_suffix('.json').write_text(json.dumps(meta,indent=2))
 print(meta['sha256'],len(body))
if __name__=='__main__':build()
