from disasm import *
import keystone as k
ks=k.Ks(k.KS_ARCH_ARM,k.KS_MODE_THUMB)
def refs(target):
 for i in range(0x11e13000,0x11e1fd00,2):
    if x[i-base+1]&0xf8==0xf0:
        for q in ['bl','b.w']:
            if x[i-base:i-base+4]==bytes(ks.asm(f'{q} {target:#x}',i)[0]):print(hex(i),q)
refs(0x11e14400)
