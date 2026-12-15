"""Live view and changes on hover on actual Thumb code with controlled Y/UV DMA frames."""
from test_menu import Lab
from test_menu import HERE, raw, sha, symbols
from reference import sample
import numpy as np
import json
from pathlib import Path

LCD=0x20144000
Y=0xef194000
UV=0xef2c1400
def setup():
    m=Lab()
    m.u.mem_map(0xc3400000,0x1000000)
    for p in (Y,UV):
        m.u.mem_map(p&~4095,0x50000)
    for offset,value in [(0x110,1),(0x200,0x300004),(0x204,(404<<16)|720),
                         (0x240,768),(0x250,768),(0x260,0),(0x210,Y),(0x220,UV)]:
        m.word(LCD+offset,value)
    yy=np.tile(np.linspace(16,235,768,dtype=np.uint8),(404,1))
    c=np.empty((202,768),np.uint8)
    c[:,::2]=np.linspace(65,186,202,dtype=np.uint8)[:,None]
    c[:,1::2]=np.linspace(65,186,384,dtype=np.uint8)
    m.u.mem_write(Y,yy.tobytes())
    m.u.mem_write(UV,c.tobytes())
    return m,yy,c

