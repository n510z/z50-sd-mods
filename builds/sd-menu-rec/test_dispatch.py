"""Walk Nikon's OK special case and dispatch i on the resulting object in Unicorn."""
from test_live import setup
from test_menu import config, BASE, raw, sha, HERE, symbols
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
import json, struct

def run():
    m,_,_=setup()
    u=m.u
    # The menu tile, context and focus come from the logged QEMU i screen.
    for a in [0x10373000,0x1037d000,0x10382000,0x10395000,0x10396000,0x10397000,
              0x1039b000,0x103e5000,0x103ea000,0x103f2000,0x10312000,0x1040f000,0x10419000,
              0x1048f000,0x11116000,0x11117000,0xc182c000,0xc1831000,0xc1832000,0xc202a000]:
        if not any(lo<=a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(a,4096)
        if BASE<=a<0x12000000:u.mem_write(a,raw[a-BASE:a-BASE+4096])
    trace=[]
    def service(u,addr,size,name):
        r=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        trace.append([name,*map(hex,r[:3])])
        if name=='ui':assert r[0]==0x158e
        if name=='allowed':m.word(r[0]+4,0)
        u.reg_write(UC_ARM_REG_R0,int(name=='ui'))
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for addr,name in [(0x1040fe34,'state'),(0x104195ba,'timer0'),(0x10419722,'timer1'),
                      (0x10419580,'timer2'),(0x103e5c5e,'allowed'),(0x103f2ada,'notification'),(0x1041e0f4,'ui'),
                      (0x1037391c,'post'),(0x11e179ec,'spawn')]:
        u.hook_add(UC_HOOK_CODE,service,name,begin=addr,end=addr)
    for a in [0xc182c3e0,0xc1831ba0]:
        off=0x11d0d614+a-0xc1800000-BASE
        u.mem_write(a,raw[off:off+32])
    m.word(0xc182c574,3)
    m.word(0xc182c324,0x3500)
    m.word(0xc202a9d8,2)
    m.word(0xc18326f8,0)
    u.mem_write(0xc202ac4c,bytes.fromhex('06000100120019000d000a0005000f00080007000c000900'))
    def grid(u,addr,size,name):
        trace.append([name])
        u.reg_write(UC_ARM_REG_R0,0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    handle=u.hook_add(UC_HOOK_CODE,grid,'stock-grid',begin=0x10397224,end=0x10397224)
    checks={}
    def check(name,i,expect):
        m.word(0xc18326f8,i)
        m.word(0xd0395eec,0)
        m.call(0x103738d4,0xc182c3e0,0x1b)
        assert trace[-1][0]==expect,trace
        checks[name]=expect
    check('picture',0,'spawn')
    check('other',1,'stock-grid')
    check('bounds',12,'stock-grid')
    original=bytes(u.mem_read(0xc202ac4c,4))
    u.mem_write(0xc202ac4c,original[2:]+original[:2])
    check('after_move_old',0,'stock-grid')
    check('after_move_new',1,'spawn')
    u.mem_write(0xc202ac4c,original)
    menu=m.files.pop(config)
    check('no_config',0,'stock-grid')
    m.files[config]=menu
    m.movie=0
    check('photo',0,'stock-grid')
    m.movie=1
    check('restored',0,'spawn')
    m.files.pop('A:\\LUTREC.ON')
    check('no_marker',0,'stock-grid')
    u.hook_del(handle)
    m.word(0xd0395eec,0)
    assert m.call(0x103e53c8)==0x13
    m.call(0x103738d4,0xc182c3e0,0x1b)
    msg=next(t for t in trace if t[0]=='post')
    assert msg[1:]==['0xc182c3e0','0x4','0x100002'],msg
    # Execute the real transition until the STRB is complete, before rendering.
    u.reg_write(UC_ARM_REG_R0,int(msg[3],16)&65535)
    u.emu_start(0x103123cf,0x103124fa,count=500)
    assert u.reg_read(UC_ARM_REG_PC)==0x103124fa and m.word(0xc182c574)==1
    obj=m.call(0x1037dc00)
    assert obj==0xc1831ba0 and m.word(obj+20)==symbols['sd_pc_i']
    m.call(0x103738d4,obj,0x1f)
    assert trace[-1][0]=='spawn' and m.word(0xd0395eec)==0x3145564c
    result=dict(sha256=sha(raw),scope='Unicorn, QEMU tile fixture. Timers, checks, messaging, task creation and file services mocked. No graphical transition.',
                grid=checks,tile=6,ok_action='0x13',event=msg[3],scene=1,object=hex(obj),trace=trace,passed=True)
    (HERE/'report/dispatch.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':run()
