# XR = XQ with one fix in the OG30 readiness check (match, phase 0 accepts the stale XJ map tag).
# Built exactly like XQ (build_q.py) from XN; afterwards the image is compared with the published XQ:
# only the match slot and the 11-byte badge text may differ.
from pathlib import Path
import sys,tempfile,struct,json,hashlib,binascii
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
B=0x10020000
sha=lambda x:hashlib.sha256(x).hexdigest()
crc=lambda x:binascii.crc_hqx(x,0)
base=(D.parent/'sd-menu-xn/out/EG1630XN.BIN').read_bytes()
xq=(D.parent/'sd-menu-xq/out/EG1630XQ.BIN').read_bytes()
assert __debug__ and sha(base)=='41e107a2c062a7706f175ae91739abbe726371d8fa2b8c5454ba39fc2fa4f41c' and not crc(base)
assert sha(xq)=='71ff05cf18459d3938a94c103f08f6501049e927261e49c2a0ea11deaab87f72'
slots=dict(armq=(0x11e13800,56),tick=(0x11e145c4,92),commit=(0x11e1340c,44),guard=(0x11e16a80,56),match=(0x11e1931c,212),display=(0x11e155f0,32))
slots.update(xn_start=(0x11e1fef0,260),xn_name=(0x11e15e88,96),xn_select=(0x11e14868,144),xn_read=(0x11e16258,128),bridge=(0x11e162d8,36),info=(0x11e15ee8,44))
script='SECTIONS {\n'+''.join(' .%s 0x%x : { KEEP(*(.%s)) %s }\n'%(k,a,k,'*(.xn_check)' if k=='xn_start' else '*(.rodata*)' if k=='xn_select' else '') for k,(a,_) in sorted(slots.items(),key=lambda x:x[1]))+'''
 .extra : { *(.text*) *(.data*) *(.bss*) *(.rodata*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}'''
sy={'resume':'0x11e144af','badge':'0x11e1bbfd','paint':'0x11e1fa2f'}
with tempfile.TemporaryDirectory() as td:
 elf=gcc.link([D/'auto.S',D/'route.c'],script,sy,'tick',Path(td),'r',flags=['-mno-unaligned-access','-Oz'])
 assert not (elf.section('.extra') or {}).get('size')
 codes={k:elf.bytes('.'+k) for k in slots}
 for k,(a,t) in slots.items():print(k,len(codes[k]),t)
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
body=bytearray(base[:-2]);changes=[]
def edit(a,data,title,old=None):
 i=a-B
 if isinstance(data,str):data=bytes(ks.asm(data,a)[0])
 prev=body[i:i+len(data)]
 assert prev==base[i:i+len(data)] and len(prev)==len(data)
 if old is not None:assert prev==old
 changes.append(dict(address=hex(a),size=len(data),name=title,before=prev.hex(),after=data.hex()))
 body[i:i+len(data)]=data
for name,(a,t) in slots.items():
 data=codes[name]
 assert len(data)<=t,(name,len(data),t)
 edit(a,data,name,None if name=='match' or name.startswith('xn_') else bytes(len(data)))
edit(0x11e144a6,'b.w 0x11e13800;nop;nop','OG30 single request',bytes.fromhex('1c4b53f82a309847'))
edit(0x11e16de4,'bl 0x11e145c4','badge worker',bytes.fromhex('04f00aff'))
edit(0x11e18d70,'b.w 0x11e155f0','badge check')
edit(0x11e1fee4,b'OG30 WAIT  ','pending',b'OG30 RETRY ')
edit(0x11e1fb9c,b'XR 2160 30P','ready',b'XM 2160 30P')
edit(0x104f0b2c,bytes.fromhex('38b5049c0094d0f5'),'stock playback queue',bytes.fromhex('dff800f0f1fee111'))
edit(0x102c07a8,bytes.fromhex('dff800f0')+struct.pack('<I',elf.symbols['bridge'])+bytes.fromhex('00bf00bf'),'open after dequeue',bytes.fromhex('474912a80c312bf0c6f808b3'))
edit(0x11e19274,'b.w 0x11e15ee8','four status fields',bytes.fromhex('06f03ab9'))
body+=struct.pack('>H',crc(body))
assert crc(body)==0 and len(body)==len(base)==len(xq)
inverse=bytearray(body[:-2])
for x in changes:
 i=int(x['address'],16)-B
 inverse[i:i+x['size']]=bytes.fromhex(x['before'])
assert inverse==base[:-2]
# Difference to XQ: only the match slot and the badge text (plus the CRC).
m0,m1=0x11e1931c-B,0x11e1931c-B+212
t0,t1=0x11e1fb9c-B,0x11e1fb9c-B+11
diff=[i for i in range(len(body)-2) if body[i]!=xq[i]]
assert diff and all(m0<=i<m1 or t0<=i<t1 for i in diff),[hex(B+i) for i in diff if not (m0<=i<m1 or t0<=i<t1)]
for k in slots:
 if k!='match':
  a=slots[k][0]-B
  assert body[a:a+len(codes[k])]==xq[a:a+len(codes[k])],k
out=D/'out/EG1630XR.BIN'
out.write_bytes(body)
report=dict(sha=sha(body),base=sha(base),xq=sha(xq),differs_from_xq=[hex(B+i) for i in (diff[0],diff[-1])],
            differing_bytes=len(diff),match_size=len(codes['match']),edits=changes,physical=False)
(D/'report/build.json').write_text(json.dumps(report,indent=2))
print(sha(body),len(diff),'bytes differ from XQ')
