import sys
sys.path.append('../sd-menu-xn')
import arm
from build_q import *
buf=bytearray(base)
for k,(a,t) in slots.items():
 bb=codes[k];buf[a-B:a-B+len(bb)]=bb
arm.f=bytes(buf)
for k in ('display','armq','tick','commit'):arm.dis(slots[k][0],len(codes[k]))
