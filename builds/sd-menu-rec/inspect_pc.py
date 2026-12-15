"""Read Thumb instructions and literal references of the pinned S144 EG."""
from build import SOURCE, BASE, EXPECTED, sha
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
import sys, struct
b=SOURCE.read_bytes()
assert sha(b)==EXPECTED
def word(a): return struct.unpack_from('<I',b,a-BASE)[0]
def show(a,n):
    a &= ~1
    for ins in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(b[a-BASE:a-BASE+n],a):
        suffix=''
        if '[pc, #' in ins.op_str:
            addr=(ins.address+4&~3)+int(ins.op_str.split('#')[1].split(']')[0],0)
            suffix=' --> '+hex(word(addr))
        print('%08x'%ins.address,ins.mnemonic,ins.op_str,suffix)
if __name__=='__main__':
    for x in sys.argv[1:]:
        a,n=x.split(':')
        show(int(a,16),int(n,16))
