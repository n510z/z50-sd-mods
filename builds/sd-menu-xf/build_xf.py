from pathlib import Path
import binascii,hashlib,struct,sys,json
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
D=Path(__file__).resolve().parent
B=0x10020000
sys.path.insert(0,str(D.parent/'s174-tools'))
from s228_wide import plan
from s229_frect import fields
sha=lambda s:hashlib.sha256(s).hexdigest()
src=(D.parent/'sd-menu-xd/out/EG1630XD.BIN').read_bytes()
assert __debug__ and sha(src)=='e5048aff32fdf07475e72eec2419104a216f2692ee05dc6aec286412333dbc29' and not binascii.crc_hqx(src,0)
img=bytearray(src[:-2])
edits=[]
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def asm(a,s):
 import re,capstone
 inv={'beq':'bne','bne':'beq','bls':'bhi','bhi':'bls'}
 def repl(m):
    return inv[m[1]]+' local'+str(m.start())+'; b.w '+m[2]+'; local'+str(m.start())+':'
 s=re.sub(r'(beq|bne|bls|bhi)\.w (0x[0-9a-f]+)',repl,s)
 result=bytes(ks.asm(s,a)[0])
 md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
 for i in md.disasm(result,a):
    if i.mnemonic in ('b.w','bl') and i.op_str.startswith('#0x11'):
        assert B<=int(i.op_str[1:],16)<B+len(src) and i.op_str[1:] in s, (s,i.op_str)
 return result
def put(a,b,name):
 if isinstance(b,str):b=asm(a,b)
 old=src[a-B:a-B+len(b)]
 assert len(old)==len(b) and img[a-B:a-B+len(b)]==old
 img[a-B:a-B+len(b)]=b
 edits.append(dict(site=hex(a),name=name,old=old.hex(),new=b.hex()))
def word(a):return struct.unpack_from('<I',src,a-B)[0]
cursor=0x11e18824
def blob(s,n):
 global cursor
 a=cursor
 if isinstance(s,str):s=asm(a,s)
 cursor+=len(s)+(-len(s)%4)
 assert cursor<=0x11e1942c and not any(src[a-B:cursor-B])
 put(a,s,n)
 return a
def hook(a,s,n,op='b.w'):
 dest=blob(s,n)
 put(a,op+' '+hex(dest),n+' branch')
 return dest
def u(v):return struct.pack('<I',v)
W=plan('4096s')
assert W['frame']['slot']==0xe18c00 and W['ring']==36
# The SD parser has already validated the suffix. Only this exact argument enters wide mode.
arg=blob(b'OG25:72/60\0','wide argument')
label=blob(b'WIDE 4096x2304 25p\0','wide label')
hook(0x11e13fc4,f"""
 bl 0x11e196be
 cmp r0,#0
 bne.w 0x11e13fce
 mov r0,r6
 ldr r1,={arg}
 bl 0x11e196be
 cmp r0,#0
 beq.w 0x11e1412c
 movs r3,#5
 str.w r3,[r8,#0x10c]
 ldr r3,={label}
 b.w 0x11e13fd0
""",'MOD01 third profile')
hook(0x11e14b5e,"""
 cmp r3,#5
 beq.w 0x11e14b68
 cmp r3,#3
 bls.w 0x11e14b68
 b.w 0x11e14b62
""",'allow 5 in sd_apply')
# Preserve mode 5 on the existing stack until all native checks have succeeded.
hook(0x11e14404,"""
 mov r5,r0
 mov sb,r1
 cmp r5,#5
 it eq
 moveq r5,#3
 b.w 0x11e14408
""",'route WIDE through OG25')
hook(0x11e14464,"""
 ldr r0,[sp]
 cmp r0,#5
 ite eq
 ldreq r0,=0x39303457
 movne r0,#0
 ldr r1,=0xd038eae8
 str r0,[r1]
 dmb ish
 cmp r4,#0
 bne.w 0x11e144e6
 b.w 0x11e14468
""",'commit selection only when idle')
mod=(D.parent/'sd-menu-wz/kit/MOD01.Z50').read_bytes().rstrip()+b'\nmode|OG25:72/60|WIDE 4096x2304 25p\n'
(D/'out/MOD01.Z50').write_bytes(mod)
hook(0x11e153ac,"""
 cmp r2,#5
 beq.w 0x11e153b2
 subs r2,#2
 cmp r2,#1
 b.w 0x11e153b0
""",'FRAME accept WIDE')
# Replace the copied parameters *after* the Guard builder, before publishing PRM1.
# Only masked fields change. Keep the height and all runtime-owned bits in the list.
wide_geo=W['geo'][0x23c:0x37c]
orig=bytearray(wide_geo)
orig[0xd0:0xd8]=u(0x0a100f90)*2
assert src[0x11e18318-B:0x11e18458-B]==orig
geo=blob(wide_geo,'wide geometry from S228')
def widths(wide):
 s=''
 for a,old,mask,v in fields(4240):
    value=v if wide else (old&mask)
    s+=f"""
    ldr r0,={a}
    ldr r1,[r0]
    ldr r2,={mask}
    bic r1,r1,r2
    ldr r2,={value}
    orr r1,r1,r2
    str r1,[r0]
    """
 return s+'dmb ish\n'
wide_test='''
 ldr r2,=0xd038eae8
 ldr r2,[r2]
 ldr r3,=0x39303457
 cmp r2,r3
'''
hook(0x11e16c32,wide_test+"""
 bne standard
 push {r0,lr}
 ldr r3,=0x09001000
 str.w r3,[r4,#0x400]
 str.w r3,[r4,#0x404]
 movw r3,#4096
 str.w r3,[r4,#0xbe0]
 movw r3,#2304
 str.w r3,[r4,#0xbe4]
 ldr r3,=72000000
 str.w r3,[r4,#0xa00]
 ldr r3,=60000000
 str.w r3,[r4,#0xa04]
"""+widths(True)+"""
 pop.w {r0,lr}
 standard:
 b.w 0x11e19650
""",'wide arm','bl')
hook(0x11e16c70,"""
 cmp r4,#0
 bne.w 0x11e16c44
"""+wide_test+"""
 bne leave
"""+widths(False)+"""
 leave:
 b.w 0x11e16c74
""",'restore movie list on idle')
# Only the Guard-specific arms of the original hooks are redirected.
def choose(at,reg,normal,wide,ret,name):
 hook(at,'push {r2,r3}\n'+wide_test+f'''
    ite eq
    ldreq {reg},={wide}
    ldrne {reg},={normal}
    pop {{r2,r3}}
    b.w {hex(ret)}
 ''',name)
for a,r in [(0x11e18660,'r0'),(0x11e186ac,'r4'),(0x11e186f8,'r6')]:
 choose(a,r,0x11e18318,geo,a+8,'geometry '+r)
choose(0x11e18570,'r0',0xeb4400,W['frame']['slot'],0x11e18578,'wide slot')
hook(0x11e185c6,'push {r2,r3}\n'+wide_test+'''
 pop {r2,r3}
 bne standard
 movw r0,#4240
 strh r0,[r4,#0x1e]
 movw r2,#2320
 b.w 0x11e185d8
 standard:
 movw r2,#2576
 b.w 0x11e185d8
''','pitch and plane')
hook(0x11e1fbc6,'''
 bne other
'''+wide_test+'''
 it eq
 moveq r1,#36
 b.w 0x11e1fbd4
 other:
 bl 0x11e1f98c
 b.w 0x11e1fbcc
''','36 slots only for WIDE')
# S228 source classification uses class 2 for 4096. Do not overwrite XD's 3216 case.
hook(0x11e1fc1c,'''
 cmp.w r1,#4096
 beq.w 0x11e1fc36
 cmp.w r1,#3840
 b.w 0x11e1fc20
''','STOP output class 2')
hook(0x11e14552,wide_test+'''
 bne normal
 ldr r3,=72000000
 str r3,[r4,#20]
 ldr r3,=60000000
 str r3,[r4,#24]
 ldr r3,=0x09001000
 b save
 normal:
 ldr r3,=0x0a000f00
 save:
 str r3,[r4]
 b.w 0x11e14556
''','MOV and encoder row 25p')
# The common store at 14554 is now inside the hook branch. Route the OG30 path separately.
hook(0x11e14578,'''
 ldr r3,=0x08700c90
 str r3,[r4]
 b.w 0x11e14556
''','OG30 native quality, no XD cap')
# Source rows for 30p as on WV. Normal UHD must still report 3840 at the copy boundary.
for a in (0x106459cc,0x106459e8):
 assert word(a)==0x08700f00 and word(a+4)==30000
 put(a,u(0x08700c90),'WV 30p source')
hook(0x11e14524,'''
 ldr r2,[r4]
 mov r5,r0
 ldr r3,=0x08700c90
 cmp r2,r3
 bne next
 ldr r2,=0x08700f00
 str r2,[r4]
 next:
 b.w 0x11e14528
''','UHD30 restore before OG30 policy')
# Keep XD pool addresses. XE moved 1b, but its child allocator tests the exact XD address.
assert word(0x1136a0f8)==0xb0364000 and word(0x1136a950)==0x25464000
put(0x11e15f5a,bytes.fromhex('40f20000c0f20000'),'LV without sensor request check')
# Distinct on-screen label. The rasterizer uses exactly eleven ASCII cells.
assert word(0x11e1fb74)==0x11e1fb9c and word(0x11e1fb78)==0x11e1fb90
badge=blob(b'4K 4096 25P\0','wide badge')
hook(0x11e1fa2a,wide_test+f"""
 ite eq
 ldreq r3,={badge}
 ldrne r3,=0x11e1fb90
 ldr r2,=0x11e1fb9c
 b.w 0x11e1fa2e
""",'badge select')
# Playback. Seed the queue with the same ten addresses that the decoder registers later.
# No change to the physical allocation (13 UHD blocks) or to SD data.
select_play="""
 ldr r3,=0xc1f6a89c
 ldr r0,[r3]
 ldr r1,[r3,#4]
 cmp.w r0,#3840
 bne trywide
 cmp.w r1,#2560
 bne other
 ldr r7,=0xe10000
 b check
 trywide:
 cmp.w r0,#4096
 bne other
 cmp.w r1,#2304
 bne other
 ldr r7,=0xd80000
 check:
 ldr r3,=0xc1f69c4c
 ldr r1,[r3,#4]
 cmp r1,r4
 bne other
 ldrb r0,[r3]
 cmp r0,#13
 bne other
 ldrb.w r0,[r3,#0xa8]
 cmp r0,#1
 bne other
 ldr r2,=0x9a3f800
 ldr r0,[r3,#0x54]
 cmp r0,r2
 bne other
 ldr.w r0,[r3,#0xa4]
 cmp r0,r2
 bne other
 adds r2,r1,r2
 bcs other
 add.w r1,r5,#16
 movs r6,#10
 mov r0,r4
 nextslot:
 str r0,[r1],#4
 add r0,r7
 subs r6,#1
 bne nextslot
 str r6,[r1]
 str r6,[r1,#4]
 str r6,[r1,#8]
 ldr.w pc,=0x104f19f3
 other:
 original:
 ldr r7,=0xbdd800
 cmp r4,#0
 beq empty
 ldr.w pc,=0x104f19d5
 empty:
 ldr.w pc,=0x104f19f3
"""
early=blob("bne original; ldr r4,[sp,#4]; cmp r4,#0; beq empty; tst r4,#31; bne other; "+select_play,'playback initial DPB list')
put(0x104f19cc,bytes.fromhex('dff800f0')+u(early|1),'early list redirect')
hook(0x11e1f7a4,"""
 cmp.w r0,#2304
 bne tall
 ldrh r1,[r4,#2]
 cmp.w r1,#4096
 beq.w 0x11e1f7b6
 b.w 0x11e1f7b2
 tall:
 cmp.w r0,#2560
 b.w 0x11e1f7a8
""",'WIDE file class')
hook(0x11e1f7ec,"""
 cmp.w r0,#4096
 bne tall
 cmp.w r1,#2304
 beq.w 0x11e1f7f8
 b.w 0x11e1f7fc
 tall:
 cmp.w r0,#3840
 b.w 0x11e1f7f0
""",'WIDE player class')
hook(0x11e1f814,"""
 cmp.w r0,#4096
 bne tall
 ldr r0,[r3,#4]
 cmp.w r0,#2304
 beq.w 0x11e1f822
 b.w 0x11e1f874
 tall:
 cmp.w r0,#3840
 b.w 0x11e1f818
""",'WIDE use same aggregate checks')
hook(0x11e1f866,"""
 ldr r3,=0xc1f6a89c
 ldr r3,[r3]
 cmp.w r3,#4096
 bne tall
 ldr r3,=0xd80000
 str r3,[sp,#0x78]
 ldr r0,=0x900000
 movw r1,#2304
 b.w 0x11e1f870
 tall:
 ldr r3,=0xe10000
 str r3,[sp,#0x78]
 b.w 0x11e1f86a
""",'WIDE decoder slot and UV')
assert word(0x11e14580)==0x08700f00
assert all(src[a-B:a-B+len(bytes.fromhex(r['old']))]==bytes.fromhex(r['old']) for r in edits for a in [int(r['site'],16)])
copy=bytearray(img)
for e in edits:
 off=int(e['site'],16)-B
 delta=bytes.fromhex(e['old'])
 copy[off:off+len(delta)]=delta
assert copy==src[:-2]
(D/'out/OG30.LAB').write_bytes((D.parent/'sd-menu-wz/kit/OG30.LAB').read_bytes())
meta=json.loads((D.parent/'sd-menu-xd/out/EG1630XD.json').read_bytes())
img+=struct.pack('>H',binascii.crc_hqx(img,0))
assert binascii.crc_hqx(img,0)==0 and B+len(img)<0x11e20000
fw=D/'out/EG1630XF.BIN'
fw.write_bytes(img)
fw.with_suffix('.json').write_text(json.dumps(dict(sha256=sha(img),source=sha(src),symbols=meta['symbols'],edits=edits,crc16=0,camera_verified=False),indent=2))
print(sha(img),hex(cursor))
