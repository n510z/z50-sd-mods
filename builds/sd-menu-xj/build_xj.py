"""Build XJ from immutable XF + three original, verified WV descriptors."""
from pathlib import Path
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
import binascii,hashlib,struct,json
D=Path(__file__).resolve().parent
B=0x10020000
def sha(x):return hashlib.sha256(x).hexdigest()
def crc(x):return binascii.crc_hqx(x,0)
def read(name,digest):
 raw=(D.parent/('sd-menu-'+name.lower())/'out'/('EG1630'+name+'.BIN')).read_bytes()
 assert __debug__ and sha(raw)==digest and not crc(raw)
 return raw
old=read('XF','67701819b90c6fecc7f05d5cdfc81242562ac050b05141d4b329e1d152d38cbd')
wv=read('WV','a32200d50bb4201f164da28fdd436c4cd9ce2098017b7c9982fec2cd2d4003e8')
image=bytearray(old[:-2])
def data(f,a,n):return f[a-B:a-B+n]
def u(n):return struct.pack('<I',n)
def word(f,a):return int.from_bytes(data(f,a,4),'little')
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def asm(a,s):return bytes(ks.asm(s,a)[0])
changes=[]
def edit(a,bb,desc):
 prev=data(old,a,len(bb))
 assert a>=B and len(prev)==len(bb) and data(image,a,len(bb))==prev
 image[a-B:a-B+len(bb)]=bb
 changes.append(dict(site=hex(a),name=desc,old=prev.hex(),new=bb.hex()))
cursor=0x11e18ec0
def code(s,key):
 global cursor
 a=cursor
 bb=asm(a,s)
 cursor+=len(bb)+(-len(bb)%4)
 assert cursor<=0x11e1942c and not any(data(old,a,cursor-a))
 edit(a,bb,key)
 return a
def tramp(site,expect,logic,key):
 assert data(old,site,8)==bytes.fromhex(expect) and not site%4
 t=code(logic,key)
 edit(site,bytes.fromhex('dff800f0')+u(t+1),key+' dispatch')
def hook(site,expect,logic,key):
 assert data(old,site,4)==bytes.fromhex(expect)
 to=code(logic,key)
 op=asm(site,'b.w '+hex(to))
 assert len(op)==4
 edit(site,op,key+' dispatch')
# One immutable layout table. Re-use the same 78 entries, replace 1B, 2D, 2E as one set.
T=0x1136a118
A=B+len(image)
assert A==0x11e1fd58 and data(old,T,324)==data(wv,T,324)
table=bytearray(data(old,T,324))
for pid,site in [(27,0x1136a0e8),(45,0x1136a94c),(46,0x1136a964)]:
 assert word(old,T+4*pid)==site
 table[4*pid:4*pid+4]=u(B+len(image))
 image+=data(wv,site,24)
TW=B+len(image)
image+=table
assert word(image,TW+4*27)==A and word(image,TW+4*45)==A+24
assert word(image,A+24+4)==60*0xc6cc00
# Only change descriptors when Nikon is constructing a fresh set of regions.
# Validate delayed FHD regions before choosing WV. The shadow word is in the project scratch
# window, next to Guard and WIDE. XJ never loads the old USB lab shadow list.
cookie=0xd038eaec
tag=0x33475657
tabs='''.word 0x11369cbc,0x11369e30,0x11369fa4,0x1136a118'''
def targets(reg):
 return f"""ldr {reg},={cookie}
 ldr {reg},[{reg}]
 push {{r3}}
 ldr r3,={tag}
 cmp {reg},r3
 pop {{r3}}
 ite eq
 ldreq {reg},={TW}
 ldrne {reg},={T}
 """
def normal(reg,index,ret):
 return f"""adr.w {reg},tab
 ldr.w {reg},[{reg},{index},lsl #2]
 ldr.w pc,={ret+1}
 .align 2
 tab:
 {tabs}
 """
tramp(0x101217a0,'38b1012807d00228',f"""
 cmp r0,#3
 bhi invalid
 bne regular
 ldr r7,={cookie}
 push {{r0}}
 movs r0,#0
 str r0,[r7]
 pop {{r0}}
 b regular
 invalid:
 movs r0,#0
 ldr.w pc,=0x101215af
 regular:
 """+normal('r7','r0',0x101217c0),'Cold layout uses XF')
# At the end of the teardown pass the native manager still holds its lock.
# Require late 1B and validate all other pending pools against FHD. Do not poll under this lock.
# A transition may have released all old pools immediately.
tramp(0x10121e48,'307828b1012805d0',f"""
 ldrb r0,[r6]
 cmp r0,#3
 blo regular
 bhi default0
 push {{r0,r1,r2,r3}}
 movs r2,#0
 ldr r1,=0xc261ef00
 ldrb r3,[r1]
 cmp r3,#2
 bne commit
 ldr r1,=0xc18db680
 ldr r3,[r1]
 cmp r3,#0
 beq immediate
 cmp r3,#1
 bne commit
 ldr r1,=0xc261edbc
 ldr r3,[r1,#108]
 ldr r0,=0xefc2c000
 cmp r3,r0
 bne commit
 ldr.w r0,[r1,#180]
 ldr.w r3,[r1,#184]
 orrs r0,r3
 bne commit
 push {{r4,r5,r6,r7}}
 ldr r1,=0xc18db870
 ldr r4,=0x11369fa4
 ldr r5,=0xc261edbc
 ldr r6,=0xc1f1dbe4
 ldr.w r0,[r1,#432]
 cmp r0,#1
 bne reject
 movs r3,#81
 held:
 ldr r0,[r1]
 cmp r0,#0
 beq checked
 cmp r0,#1
 bne reject
 ldr r0,[r4]
 cmp r0,#0
 beq reject
 ldr r7,[r0,#16]
 ldr r2,[r5]
 cmp r7,r2
 bne reject
 ldr r2,[r6,#4]
 cmp r7,r2
 bne reject
 ldr r7,[r0,#4]
 ldr r2,[r6,#8]
 cmp r7,r2
 bne reject
 checked:
 adds r1,#16
 adds r4,#4
 adds r5,#4
 adds r6,#104
 subs r3,#1
 bne held
 pop {{r4,r5,r6,r7}}
 movs r2,#0
 b profile
 reject:
 pop {{r4,r5,r6,r7}}
 movs r2,#0
 b commit
 immediate:
 ldr r1,=0xc261edbc
 ldr r3,[r1,#108]
 ldr.w r0,[r1,#180]
 orrs r3,r0
 ldr.w r0,[r1,#184]
 orrs r3,r0
 bne commit
 profile:
 ldr r1,=0xc24df5f4
 ldr r3,[r1]
 cmp r3,#1
 bne commit
 ldr r1,=0xd0395ec0
 ldr r3,[r1]
 ldr r0,=0x3154474f
 cmp r3,r0
 bne commit
 ldr r1,=0xd038eae0
 ldr r3,[r1]
 ldr r0,[r1,#8]
 orrs r3,r0
 bne commit
 ldr r0,[r1,#4]
 ldr r3,=0x52353247
 cmp r0,r3
 beq commit
 ldr r2,={tag}
 commit:
 ldr r1,={cookie}
 str r2,[r1]
 dmb ish
 cmp r2,#0
 pop {{r0,r1,r2,r3}}
 beq regular
 ldr r7,={TW}
 ldr.w pc,=0x10121e67
 default0:
 movs r0,#0
 regular:
 """+normal('r7','r0',0x10121e66),'New layout after FHD teardown')
# The native check sees the *target* descriptor of a pending pool on retry.
# Compare against the actual live pool intervals first, on both allocator passes.
# Only touch switches between the known FHD and UHD layouts. Fail via Nikon's
# own "defer" return (the original prologue has already saved r4-r7 and lr).
# Manager descriptors use a 104-byte stride (see 0x100e4ca8..0x100e4cf8).
assert 0xc1f1dbe4+27*104==0xc1f1e6dc and word(old,0x100e5040)==0xc1f1dbe4
FHD=0x11369fa4
for tab in [FHD,T,TW]:
 assert all(27<=k<=53 for k in range(81) if word(image,tab+k*4))
assert word(image,word(image,TW+29*4)+4)==0x3e1fc00
old1b=word(old,FHD+27*4)
assert word(old,old1b+16)==0xefc2c000 and word(old,old1b+4)==0x220b000
assert word(image,A+16)==0xf236ac00 and word(image,A+4)==0x220b000
assert word(old,0x1136a0e8+16)==0xb0364000 and word(old,0x1136a0e8+4)==0x2d9c000
tramp(0x10121818,'32b1012a06d0022a',"""
 cmp r2,#2
 blo native
 cmp r2,#3
 bhi native
 push {r0,r1,r2,r3}
 ldr r4,=0xc18dba20
 ldr r6,=0xc261ee28
 ldr r7,=0xc1f1e6dc
 movs r3,#27
 pending:
 ldr r0,[r4]
 cmp r0,#0
 beq advance
 ldr r0,[r6]
 cmp r0,#0
 beq advance
 ldr r1,[r7,#4]
 cmp r1,r0
 bne conflict
 ldr r1,[r7,#8]
 cmp r1,#0
 beq conflict
 adds r1,r0
 bcs conflict
 ldr r2,[r5,#16]
 cmp r2,r1
 bhs advance
 ldr r1,[r5,#4]
 adds r2,r1
 bcs conflict
 cmp r2,r0
 bhi conflict
 advance:
 adds r4,#16
 adds r6,#4
 adds r7,#104
 adds r3,#1
 cmp r3,#54
 blo pending
 pop {r0,r1,r2,r3}
 b native
 conflict:
 pop {r0,r1,r2,r3}
 ldr.w pc,=0x10121869
 native:
 cmp r2,#3
 blo regular
 bhi invalid
 """+targets('r2')+"""
 ldr.w pc,=0x10121837
 invalid:
 ldr.w pc,=0x10121869
 regular:
 """+normal('r2','r2',0x10121836).replace('adr.w r2,tab','push {r3}\n adr.w r3,tab').replace('[r2,r2,lsl #2]','[r3,r2,lsl #2]\n pop {r3}'),'Overlap check follows committed map')
tramp(0x10122350,'287828b1012805d0',"""
 ldrb r0,[r5]
 cmp r0,#3
 blo regular
 bhi default0
 """+targets('r7')+"""
 ldr.w pc,=0x1012236f
 default0:
 movs r0,#0
 regular:
 """+normal('r7','r0',0x1012236e),'Deferred allocation follows committed map')
tramp(0x101264ec,'032807d000201ee4',f"""
 cmp r0,#3
 bne invalid
 ldr r0,=0xc261edbc
 ldr r0,[r0,#108]
 push {{r1}}
 ldr r1,=0xf236ac00
 cmp r0,r1
 pop {{r1}}
 ite eq
 ldreq r0,={A}
 ldrne r0,=0x1136a0e8
 ldr.w pc,=0x10126503
 invalid:
 movs r0,#0
 ldr.w pc,=0x10125d33
 """,'IMP child uses actual pool 1B')
# Request the intermediate 1080 setting for OG30, even when reselecting it.
# The original menu performs its idle/error checks before arriving here.
hook(0x11e14478,'424503d1',"""
 cmp r5,#2
 beq change
 cmp r2,r8
 bne change
 b.w 0x11e1447c
 change:
 b.w 0x11e14484
 """,'Always pass OG30 through Full HD 30')
# Never grow an XF allocation. Check active bases AND the allocator runtime capacity.
hook(0x11e1fbce,'1e2808bf',f"""
 cmp r0,#30
 bne done
 movs r1,#48
 ldr r2,={cookie}
 ldr r2,[r2]
 ldr r3,={tag}
 cmp r2,r3
 bne done
 ldr r2,=0xc18dba20
 ldr r3,[r2,#32]
 ldr r0,[r2,#36]
 orrs r0,r3
 bne done
 ldr r2,={0xc1f1dbe4+104*29+8}
 ldr r3,[r2]
 ldr r0,=0x3e1fc00
 cmp r3,r0
 bne done
 ldr r2,=0xc261edbc
 ldr r3,[r2,#112]
 ldr r0,=0xf1c5ac00
 cmp r3,r0
 bne done
 ldr r3,[r2,#116]
 ldr r0,=0xede3b000
 cmp r3,r0
 bne done
 ldr r3,[r2,#108]
 ldr r0,=0xf236ac00
 cmp r3,r0
 bne done
 ldr.w r3,[r2,#180]
 ldr r0,=0x8af00000
 cmp r3,r0
 bne done
 ldr.w r3,[r2,#184]
 ldr r0,=0xb987d000
 cmp r3,r0
 bne done
 ldr r2,={0xc1f1dbe4+104*45}
 ldr r3,[r2,#4]
 ldr r0,=0x8af00000
 cmp r3,r0
 bne done
 ldr r3,[r2,#8]
 ldr r0,=0x2e97d000
 cmp r3,r0
 bne done
 movs r1,#60
 done:
 b.w 0x11e1fbd4
 """,'WV 60-slot ring only inside verified WV regions')
# Gate Guard before it can arm PRM1 on a stale WV layout, e.g. a coalesced switch.
hook(0x11e1bb98,'124bd3f8',f"""
 ldr r2,={cookie}
 ldr r2,[r2]
 ldr r3,={tag}
 cmp r2,r3
 beq deny
 ldr r3,=0xd038e000
 ldr.w r2,[r3,#0xae0]
 b.w 0x11e1bb9e
 deny:
 movs r0,#0
 bx lr
 """,'Do not arm tall or wide geometry on WV memory')
# Restore both unmodified WV descriptor classifications for 3216x2160 only.
edit(0x11e1fbfa,asm(0x11e1fbfa,'nop'),'WV input class for 3216')
edit(0x11e1fc30,asm(0x11e1fc30,'nop'),'WV output class for 3216')
# Additional fixed read-only telemetry pages. No user-controlled addresses or writes.
hook(0x11e1f4e8,'072d0fd9',f"""
 cmp r5,#7
 bhi extended
 b.w 0x11e1f50c
 extended:
 cmp r5,#14
 bls known
 b.w 0x11e1f4ec
 known:
 ldr r0,=0xc24df5f4
 ldr r0,[r0]
 cmp r0,#1
 beq video
 b.w 0x11e1f516
 video:
 subs r1,r5,#8
 adr.w r0,pages
 add.w r0,r0,r1,lsl #4
 add r2,sp,#0x28
 movs r1,#4
 next:
 ldr r3,[r0],#4
 ldr r3,[r3]
 str r3,[r2],#4
 subs r1,#1
 bne next
 b.w 0x11e1f4f2
 .align 2
 pages:
 .word 0xd0395ec0,0xd0395ec4,0xd038eae0,{cookie}
 .word 0xc261ee28,0xc261ee70,0xc261ee74,{0xc1f1dbe4+104*45+8}
 .word 0xc1816a40,0xc24dfb0c,0xc18c0650,0xc233f2e8
 .word 0xc180a808,0xc180a80c,0xc18fae0c,0xd038eae4
 .word 0xc18db680,0xc18dba20,0xc18dba34,0xc18dba44
 .word 0xc261ee2c,0xc261ee30,0xc18dbb40,0xc18dbb50
 .word 0xc18dba30,0xc18dba40,{0xc1f1dbe4+104*29+8},{0xc1f1dbe4+104*27+8}
 """,'Read-only mode, pool, queue and frame counters')
assert data(old,0x11e1fb9c,11)==b'OG 2160 30P'
edit(0x11e1fb9c,b'XJ 2160 30P','Identify the OG30 path on screen')
# Show actual 30p allocation state, not just the selection from MOD01.
retry=B+len(image)
image+=b'OG30 RETRY '+bytes(1)
hook(0x11e18d70,"06f05dbe",f"""
 cmp r6,#30
 bne finish
 push {{r0,r1,r3}}
 ldr r0,={cookie}
 ldr r0,[r0]
 ldr r1,={tag}
 cmp r0,r1
 bne no
 ldr r0,=0xc261ef00
 ldrb r0,[r0]
 cmp r0,#3
 bne no
 ldr r0,=0xc18dba20
 ldr r1,[r0,#32]
 ldr r3,[r0,#36]
 orrs r3,r1
 bne no
 ldr r0,={0xc1f1dbe4+104*29+8}
 ldr r1,[r0]
 ldr r3,=0x3e1fc00
 cmp r1,r3
 bne no
 ldr r0,=0xc261edbc
 ldr r1,[r0,#112]
 ldr r0,=0xf1c5ac00
 cmp r1,r0
 bne no
 ldr r0,=0xc261edbc
 ldr r1,[r0,#116]
 ldr r0,=0xede3b000
 cmp r1,r0
 bne no
 ldr r0,=0xc261edbc
 ldr r1,[r0,#180]
 ldr r0,=0x8af00000
 cmp r1,r0
 bne no
 ldr r0,=0xc261edbc
 ldr r1,[r0,#184]
 ldr r0,=0xb987d000
 cmp r1,r0
 bne no
 ldr r0,={0xc1f1dbe4+104*45+4}
 ldr r1,[r0]
 ldr r0,=0x8af00000
 cmp r1,r0
 bne no
 ldr r0,=0xc261edbc
 ldr r1,[r0,#108]
 ldr r0,=0xf236ac00
 cmp r0,r1
 bne no
 ldr r0,={0xc1f1dbe4+104*45+8}
 ldr r0,[r0]
 ldr r1,=0x2e97d000
 cmp r0,r1
 beq ready
 no:
 ldr r2,={retry}
 ready:
 pop {{r0,r1,r3}}
 finish:
 b.w 0x11e1fa2e
 """,'Warn if FHD was skipped or 4K regions were not recreated')
# Verify every edit is reversible and no inherited code or data was moved.
undo=bytearray(image[:len(old)-2])
for e in changes:
 a=int(e['site'],16)-B
 original=bytes.fromhex(e['old'])
 undo[a:a+len(original)]=original
assert undo==old[:-2]
image+=struct.pack('>H',crc(image))
assert not crc(image) and B+len(image)<0x11e20000
out=D/'out'
fw=out/'EG1630XJ.BIN'
fw.write_bytes(image)
meta=json.loads((D.parent/'sd-menu-xf/out/EG1630XF.json').read_bytes())
fw.with_suffix('.json').write_text(json.dumps(dict(sha256=sha(image),source=sha(old),wv=sha(wv),symbols=meta['symbols'],edits=changes,table=hex(TW),records=hex(A),camera_verified=False,crc16=0),indent=2))
for name in ['MOD01.Z50','OG30.LAB']:
 (out/name).write_bytes((D.parent/'sd-menu-xf/out'/name).read_bytes())
print(sha(image),hex(cursor),hex(B+len(image)))
