# SPDX-License-Identifier: GPL-3.0-or-later
"""EG1630XE = verified EG1630XD + three edits.

1. 4K encoder ring. WX shrank pool 0x1136a94c from 0x2e97d000 (60 slots of
   0xc6cc00, stock/WW) to 0x25464000 (40; XD gives OG30 48). OG30 stopped at
   exactly 30 (40 slots) and 45 (48 slots) frames. Buffer 0x1b (0x2d9c000) is
   moved from 0xb0364000 to the top of the unused 0xb3100000..0xb8821000 gap,
   so the ring can grow to 0x2ab85000 = 55 slots for 2160-row modes. Tall
   OG25 ('G25R' guard or 'OG25' word) keeps 40.
2. OG30 rates: the XD cap is removed, the quality menu gives the same three
   pairs as stock UHD (High 180/150, Normal 144/120, Low 72/60).
3. Live View 720x442 -> 720x480 expansion without the XC sensor-request check
   (exact XB bytes); before the first REC the request was not 5.
"""
from pathlib import Path
import hashlib,struct,json,binascii,sys
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'sd-menu-xd/out/EG1630XD.BIN'
FW=HERE/'out/EG1630XE.BIN'
BASE=0x10020000
XD='e5048aff32fdf07475e72eec2419104a216f2692ee05dc6aec286412333dbc29'
RING_BASE=0x8af00000
B1B_SIZE=0x2d9c000
GAP_END=0xb8821000
SLOT=0xc6cc00
SLOTS=55
def sha(b):return hashlib.sha256(b).hexdigest()
def build():
 if not __debug__:raise RuntimeError('Enable assertions')
 src=SOURCE.read_bytes()
 assert sha(src)==XD and binascii.crc_hqx(src,0)==0
 body=bytearray(src[:-2])
 edits=[]
 ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
 def asm(at,code):return bytes(ks.asm(code,at)[0])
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
 new_1b=GAP_END-B1B_SIZE
 capacity=new_1b-RING_BASE
 assert SLOTS*SLOT<=capacity and new_1b%0x1000==0
 # pool record 0x1136a0e8 (0x1b) and ring record 0x1136a94c
 assert struct.unpack_from('<6I',body,0x1136a0e8-BASE)==(0x68,B1B_SIZE,0x16ce000,0,0xb0364000,0x700)
 assert struct.unpack_from('<6I',body,0x1136a94c-BASE)[1]==0x25464000
 assert struct.unpack_from('<I',body,0x1136a95c-BASE)[0]==RING_BASE
 assert struct.unpack_from('<I',body,0x1136a974-BASE)[0]==GAP_END
 patch(0x1136a0f8,'004036b0',struct.pack('<I',new_1b),'0x1b pool to gap top')
 patch(0x1136a950,'00404625',struct.pack('<I',capacity),'4K ring capacity')
 a=append('''
    cmp r1,#60
    bne resume
    ldrb r4,[r7]
    cmp r4,#2
    bne resume
    push {r2,r3}
    movs r1,#40
    ldr r2,=0xd038eae4
    ldr r2,[r2]
    ldr r3,=0x52353247
    cmp r2,r3
    beq done
    ldr r2,=0xd038eae0
    ldr r2,[r2]
    ldr r3,=0x3532474f
    cmp r2,r3
    beq done
    movs r1,#%d
 done:
    pop {r2,r3}
 resume:
    ldr r0,=0xc261ef24
    b.w 0x11e1849a
 '''%SLOTS)
 patch(0x11e18486,'07f093bb','b.w %#x'%a,'4K ring 55 slots for 2160 rows')
 patch(0x11e14578,'0bf0c4bb',bytes.fromhex('054bebe7'),'OG30 stock rate pairs (XB bytes)')
 patch(0x11e15f5a,'09f073be00bf00bf',bytes.fromhex('40f20000c0f20000'),'LV 3:2 rectangle without sensor check (XB bytes)')
 body.extend(bytes(-len(body)%4))
 body.extend(struct.pack('>H',binascii.crc_hqx(body,0)))
 assert BASE+len(body)<0x11e20000 and binascii.crc_hqx(body,0)==0
 restored=bytearray(body[:len(src)-2])
 for e in edits:
    i=int(e['site'],16)-BASE
    restored[i:i+len(e['old'])//2]=bytes.fromhex(e['old'])
 assert restored==src[:-2]
 meta=dict(sha256=sha(body),xd_sha256=XD,length=len(body),edits=edits,ring_slots_2160=SLOTS,
           pool_1b=hex(new_1b),ring_capacity=hex(capacity),camera_verified=False,crc16=0,
           symbols=json.loads((SOURCE.with_suffix('.json')).read_text())['symbols']|{'xe_ring':a})
 FW.parent.mkdir(exist_ok=True)
 FW.write_bytes(body)
 FW.with_suffix('.json').write_text(json.dumps(meta,indent=2))
 print(meta['sha256'],len(body),hex(a),hex(new_1b),hex(capacity))
if __name__=='__main__':build()
