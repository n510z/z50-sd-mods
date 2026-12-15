"""Compile a throwaway WR test translation unit. No EG or card image is produced.
Hardware, RTOS and normal Nikon UI execution are not part of the fixture.
"""
import json
import struct
import tempfile
from pathlib import Path

import numpy as np
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from build import HERE, LUT, gcc, sha
from test_live import LCD, setup
from test_menu import Lab, STACK, raw

CODE = 0x11800000
COLOR = 0xed127000
ALPHA = 0xed1cfc00
Y = 0xf1c5ac00
UV = 0xf1d88000
SCENE = 0xc182c574
LOADER = 0xd0395ee0


def compile_test():
    # Only the temporary copy gets these wiring changes.
    menu = (HERE/'menu.c').read_text()
    if '#include "monitor_live.inc"' not in menu:
        menu = menu.replace('grid_t grid;', 'grid_t grid;\n'
            '    volatile unsigned monitor_epoch,monitor_busy; void *volatile monitor_data;\n'
            '    unsigned monitor_enabled;')
        menu = menu.replace('#include "cube_io.inc"',
            'static void monitor_choose(state_t *s,const cube_t *next);\n#include "cube_io.inc"')
        menu = menu.replace('#include "guide.inc"', '#include "guide.inc"\n#include "monitor_live.inc"')
        # Simulate the hook only for successfully validated private candidates.
        code = (HERE/'cube_io.inc').read_text().replace(
            'cube_t *old=s->cube;', 'if (s==state()) monitor_choose(s,next);\n    cube_t *old=s->cube;')
        menu = menu.replace('#include "cube_io.inc"', code)
    menu += r"""
unsigned monitor_load(unsigned enabled,unsigned off) {
    state_t *s=reserve();
    if (!s) return 99;
    s->monitor_enabled=enabled;
    return load3(s,off?"OFF":"SUNSET.Z3D","A:\\SUNSET.Z3D");
}
unsigned monitor_tick(unsigned guide) {
    state_t *s=state();
    s->grid_id=guide;
    return s->monitor_data?monitor_frame(s,s->monitor_data,1):0;
}
unsigned monitor_open(void) {
    state_t *s=state();
    return monitor_prepare_menu(s)?(s->monitor_enabled?2:1):0;
}
unsigned monitor_vars(void) { return (unsigned)&state()->monitor_epoch; }
unsigned monitor_status(void) {
    state_t *s=state();
    return s->monitor_busy + (s->monitor_data?2:0);
}
"""
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        (work/'experiment.c').write_text(menu, encoding='utf-8')
        stock = struct.unpack_from('<205H', (LUT/'STOCK.NKC').read_bytes(), 16)
        (work/'stock.h').write_text('static const uint16_t stock[205] = {' + ','.join(map(str,stock))+'};')
        flags = ['-mno-unaligned-access','-I'+str(HERE),'-Wl,-u,monitor_tick','-Wl,-u,monitor_status','-Wl,-u,monitor_open','-Wl,-u,monitor_vars']
        obj = gcc.link([work/'experiment.c'], gcc.LOADER_LD, {'BASE':hex(CODE)},
                       'monitor_load', work, 'experiment', flags=flags)
        return obj.bytes('.text'), obj.symbols


def test_monitor_live():
    code, names = compile_test()
    tasks = []
    normal_service = Lab.service
    def service(self, u, addr, size, name):
        if name not in ('cre','sta'):
            return normal_service(self,u,addr,size,name)
        if name == 'cre':
            tasks.append(self.word(u.reg_read(UC_ARM_REG_R0)+8))
        u.reg_write(UC_ARM_REG_R0, 17 if name == 'cre' else 0)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    try:
        Lab.service = service
        m, yy, cc = setup()
    finally:
        Lab.service = normal_service
    u = m.u
    u.mem_map(CODE, (len(code)+4095)&~4095)
    u.mem_write(CODE,code)
    for p,size in [(COLOR,0x100000),(Y&~4095,0x60000),(UV&~4095,0x40000),(SCENE&~4095,4096)]:
        if not any(lo<=p<=hi for lo,hi,_ in u.mem_regions()):
            u.mem_map(p,size)
    # setup() initializes WR state. Request a new independent test state.
    m.word(0xd0395ef0,0)
    m.word(0xd0395ef4,0)
    y = np.resize(yy,(480,768)).tobytes()
    uv = np.resize(cc,(240,768)).tobytes()
    u.mem_write(Y,y)
    u.mem_write(UV,uv)
    for offset,value in [(0x2440,COLOR),(0x24c0,ALPHA),(0x204,(480<<16)|720),(0x210,Y),(0x220,UV)]:
        m.word(LCD+offset,value)
    m.word(SCENE,0)
    m.word(LOADER,0)
    def osd():
        return bytes(u.mem_read(COLOR,691200)),bytes(u.mem_read(ALPHA,345600))
    def tick(guide=0):
        return m.call(names['monitor_tick'],guide)
    def select(enabled=1,off=0):
        return m.call(names['monitor_load'],enabled,off)
    # Fully transparent pixels have non-zero underlying color too.
    u.mem_write(COLOR, b'\x12\x34\x56\x78'*172800)
    # Keep a partially opaque pair and an unrelated 254-valued UI pixel.
    u.mem_write(ALPHA,b'\xff\x00\xfe\xfe')
    original = osd()
    assert select(0)==0 and not tasks and tick()==0
    assert select()==0 and len(tasks)==1 and m.call(names['monitor_status'])==3
    assert tick()==480
    before = osd()
    assert before[0][:8]==original[0][:8] and before[1][:4]==original[1][:4]
    assert before[1][4:]==b'\xfe'*(345600-4)
    # New synthetic frame changes the LCD only. The monitor never writes to DMA.
    assert u.mem_read(Y,len(y))==y and u.mem_read(UV,len(uv))==uv
    altered = bytes([180])*len(y)
    u.mem_write(Y,altered)
    assert tick()==480 and osd()[0]!=before[0]
    assert u.mem_read(Y,len(y))==altered and u.mem_read(UV,len(uv))==uv
    m.word(SCENE,3)
    assert tick()==0 and osd()==original
    m.word(SCENE,0)
    u.mem_write(Y,y)
    assert tick()==480 and osd()==before
    m.word(LOADER,0x314e5552)
    assert tick()==0 and osd()==original
    m.word(LOADER,0)
    assert tick(9)==0 and osd()==original
    m.word(LCD+0x204,(404<<16)|720)
    assert tick()==404
    alpha = osd()[1]
    assert alpha[:38*720]==original[1][:38*720] and alpha[442*720:]==original[1][442*720:]
    assert alpha[38*720:442*720]==b'\xfe'*(404*720)
    m.word(LCD+0x220,UV+4)
    assert tick()==0 and osd()==original
    m.word(LCD+0x220,UV)
    m.word(LCD+0x2440,COLOR+4)
    assert tick()==0 and osd()==original
    m.word(LCD+0x2440,COLOR)
    u.mem_write(UV+20*768,bytes(768))
    assert tick()==0 and osd()==original
    u.mem_write(UV,uv)
    assert tick()==404
    # Nikon takes over an already painted pair, with a different color.
    pos = 100*720+60
    u.mem_write(COLOR+pos*2,b'\x88'*4)
    u.mem_write(ALPHA+pos,b'\xff\xff')
    assert tick()==404
    assert select(off=1)==0
    # Execute the real task epilogue, stopping at the RTOS task-exit service.
    u.reg_write(UC_ARM_REG_SP,STACK+0xe0000)
    u.emu_start(tasks[0],0x1005223c,count=180000000)
    assert u.reg_read(UC_ARM_REG_PC)==0x1005223c and m.call(names['monitor_status'])==0
    expected = list(map(bytearray,original))
    expected[0][pos*2:pos*2+4]=b'\x88'*4
    expected[1][pos:pos+2]=b'\xff\xff'
    assert osd()==tuple(expected)
    assert u.mem_read(Y,len(y))==y and u.mem_read(UV,len(uv))==uv
    assert m.call(names['monitor_open'])==1
    m.files['A:\\MONITOR.ON']=b'1'
    assert m.call(names['monitor_open'])==2
    assert select()==0 and len(tasks)==2
    assert m.call(names['monitor_open'])==0   # worker active, no RUN1 owner
    base = m.call(names['monitor_vars'])
    frames = []
    def wait(machine,n):
        assert machine.waits[-1]==60
        frames.append(machine.word(base+4))
        if len(frames)==1:
            assert osd()[1][200*720]==254
            machine.word(LOADER,0x314e5552)
        elif len(frames)==2:
            assert osd()==tuple(expected)
            machine.word(LOADER,0)
        elif len(frames)==3:
            assert osd()[1][200*720]==254
            machine.word(base,machine.word(base)+1)
        else:
            raise AssertionError('worker failed to exit')
    m.on_wait=wait
    u.reg_write(UC_ARM_REG_SP,STACK+0xe0000)
    u.emu_start(tasks[-1],0x1005223c,count=180000000)
    assert u.reg_read(UC_ARM_REG_PC)==0x1005223c and m.call(names['monitor_status'])==0
    assert frames==[2,1,2] and osd()==tuple(expected)
    result = dict(passed=True, worker_states=frames, host_sha256=sha(raw), isolated_text_sha256=sha(code),
                  source_sha256=sha((HERE/'monitor_live.inc').read_bytes()),
                  scope='Isolated ARM / mocked SD and task launch, explicit frame calls. No camera timing or recording.',
                  height=[404,480], opaque_ui_preserved=True, new_frame_changed=True, y_uv_unchanged=True,
                  rejected=['wrong pair','wrong OSD address','zero UV stripe'],
                  paused=['menu','loader','grid'], task_released_after_off=True)
    print(result,flush=True)
    (HERE/'report/monitor-live.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    test_monitor_live()

