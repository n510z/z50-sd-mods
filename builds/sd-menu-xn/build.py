from pathlib import Path
import sys,tempfile,struct,json,hashlib,binascii
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
B=0x10020000
XM=D.parent/'sd-menu-xm/out/EG1630XM.BIN'
fw=XM.read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
crc=lambda x:binascii.crc_hqx(x,0)
assert __debug__ and sha(fw)=='9da748669619739b16141a605440eafe347a97f2c7fe10807ffc58f145cb6373' and not crc(fw)
slots={'start':(0x11e1fef0,0x11e1fffc),'read':(0x11e16258,0x11e162fc),'select':(0x11e14868,0x11e148f8),'name':(0x11e15e88,0x11e15f14)}
script='SECTIONS {\n'+''.join(' .xn_%s 0x%x : { KEEP(*(.xn_%s)) %s }\n'%(k,a,k,'*(.xn_check) *(.rodata*)' if k=='start' else '') for k,(a,_) in sorted(slots.items(),key=lambda x:x[1]))+'''
 .extra : { *(.text*) *(.data*) *(.bss*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}'''
with tempfile.TemporaryDirectory() as td:
 elf=gcc.link([D/'route.c'],script,{},'route',Path(td),'xn',flags=['-mno-unaligned-access','-Oz'])
 assert not (elf.section('.extra') or {}).get('size')
 codes={k:elf.bytes('.xn_'+k) for k in slots}
 for k,(a,t) in slots.items():print(k,len(codes[k]),t-a)
 raw=bytearray(fw[:-2])
 edits=[]
 def patch(a,old,new,name):
  i=a-B
  assert len(old)==len(new) and fw[i:i+len(old)]==raw[i:i+len(old)]==old
  raw[i:i+len(new)]=new
  edits.append(dict(site=hex(a),name=name,old=old.hex(),new=new.hex()))
 for k,(a,t) in slots.items():
  code=codes[k]
  assert len(code)<=t-a
  if k=='start':
   assert a==B+len(raw)
   raw.extend(code)
  else:patch(a,bytes(len(code)),code,k)
 assert elf.symbols['route']==slots['start'][0]+1
 patch(0x104f0b2c,bytes.fromhex('38b5049c0094d0f5'),bytes.fromhex('dff800f0')+struct.pack('<I',elf.symbols['route']),'playback request')
 raw.extend(bytes(-len(raw)%4))
 raw.extend(struct.pack('>H',crc(raw)))
 assert crc(raw)==0 and B+len(raw)<=0x11e20000
 check=raw[:len(fw)-2]
 for x in edits:
  off=int(x['site'],16)-B
  check[off:off+len(x['old'])//2]=bytes.fromhex(x['old'])
 assert check==fw[:-2]
 out=D/'out/EG1630XN.BIN'
 out.write_bytes(raw)
 (D/'report/build.json').write_text(json.dumps(dict(sha256=sha(raw),base=sha(fw),length=len(raw),crc16=crc(raw),camera_tested=False,edits=edits,append=codes['start'].hex()),indent=2))
 print(sha(raw))
