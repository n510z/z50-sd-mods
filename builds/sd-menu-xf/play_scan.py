from disasm import *
import re
for val in (0x7e9000,0xbdd800,0x08700f00,0x00000870,0x00000f00):
 print(hex(val),[hex(i.start()+base) for i in re.finditer(re.escape(struct.pack('<I',val)),x) if 0x104b0000<=i.start()+base<0x10520000][:50])
for i in range(0x104b0000,0x10520000,2):
 p=i-base
 if x[p+1]&0xf8!=0xf0 or x[p+2]!=0x70:continue
 for ins in d.disasm(x[p:p+4],i):
    if '#0x870' in ins.op_str:print(hex(i),ins.mnemonic,ins.op_str)
for a in [0x104b3510,0x104f0ed0,0x104f12d4,0x104f1c00,0x10518b18,0x10518b28]:
 for i in range(a-4098,a,2):
    if x[i-base+1] not in (*range(0x48,0x50),0xf8):continue
    for ins in d.disasm(x[i-base:i-base+4],i,count=1):
        if 'pc, #' in ins.op_str and ins.mnemonic.startswith('ldr') and (i+4&~3)+int(ins.op_str.split('#')[1].split(']')[0],0)==a: print(hex(a),hex(i),ins.op_str)
