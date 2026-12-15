from diff import *
d=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
def show(im,a,b):
 for i in d.disasm(im[a-base:b-base],a):
  print('%08x'%i.address,i.mnemonic,i.op_str)
if __name__=='__main__':
 show(x,0x11e18458,0x11e187f0)
