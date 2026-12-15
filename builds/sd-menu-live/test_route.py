"""Dispatch isolation and fallthrough cases on the assembled EG, simulated spawn."""
from test_live import setup
from test_menu import config, symbols, raw, sha, HERE, BASE
from build import SOURCE
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR
import struct, json

def run():
    m,_,_=setup()
    old=SOURCE.read_bytes()
    page=0x11d3f1b4-BASE
    a=page+20
    assert raw[page:a]==old[page:a] and raw[a+4:page+35*8]==old[a+4:page+35*8]
    cb=struct.unpack_from('<I',raw,a)[0]
    assert cb==symbols['sd_pc_i']
    for addr in (0xc182c000,0xc202a000,0x10382000):
        if not any(l<=addr<=h for l,h,_ in m.u.mem_regions()): m.u.mem_map(addr,4096)
    hits=[]
    def end(u,addr,size,user):
        hits.append(user)
        u.reg_write(UC_ARM_REG_R0,0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for addr,name in [(0x10382b14,'Nikon'),(0x11e179ec,'NKAAPP')]:
        m.u.hook_add(UC_HOOK_CODE,end,name,begin=addr,end=addr)
    def trial(scene=1,key=0x1f,movie=1,busy=False,sd=True):
        m.u.mem_write(0xc182c574,bytes([scene]))
        
        
        m.movie=movie
        m.word(0xd0395ee0,0x314e5552 if busy else 0)
        m.word(0xd0395eec,0)
        if not sd: del m.files[config]
        assert m.call(cb,key)==0 and not m.position
        assert m.word(0xd0395eec)==(0x3145564c if hits[-1]=='NKAAPP' else 0)
    trial()
    for args in [dict(scene=29),dict(scene=3),dict(key=0x1b),dict(key=3),dict(key=5),
                 dict(movie=0),dict(busy=True),dict(sd=False)]:trial(**args)
    assert hits==['NKAAPP']+['Nikon']*8
    print(hits)
    (HERE/'report/route.json').write_text(json.dumps(dict(sha256=sha(raw),callback=hex(cb),
        scope='Unicorn, stubbed previous handler and task creation',targets=hits),indent=2))

if __name__=='__main__':run()
