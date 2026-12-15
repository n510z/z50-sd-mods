from build_xd import *
sys.path.insert(0,str(ROOT/'emulator/emulator'))
from recording_lab import RecordingLab,MODES
from z50_native import Context,RAM
from unicorn.arm_const import *
from unicorn import UC_HOOK_CODE
raw=FW.read_bytes()
def setup(c,og):
 for a in (0xd0395000,0xd038e000,0xd038c000,0xc24df000,0xc24e9000,0xc18c0000,0xc1816000):
    c.map(a,4096)
 c.word(0xc24df5f4,1)
 if og:
    c.word(0xd0395ec0,0x3154474f)
    c.word(0xd0395ec4,0x3154474f)
    if og==25:c.word(0xd038eae0,0x3532474f)
    c.write(0xc24e96fc,struct.pack('<III',2,4 if og==30 else 5,0))
results=[]
def start(og=0):
 lab=RecordingLab(raw)
 c=lab.c
 setup(c,og)
 for mode in (['4k'+str(og)] if og else list(MODES)):
    for q in range(3):
        r=lab.run(mode,q)

        w,h=struct.unpack_from('<HH',bytes.fromhex(r['mode_record_hex']))
        expected={25:(3840,2560),30:(3216,2160)}.get(og,(3840,2160) if mode.startswith('4k') else (1920,1080))
        assert (w,h)==expected and r['recordable_ms']>0 and r['verdict']=='unknown_after_start_gate',r
        rates=r['bitrate_max_average_mbps']
        if og==30:
            assert rates==[[96,80],[120,100],[72,60]][q] and rates==r['encoder_max_average_mbps'],r
        else:
            if not hasattr(lab,'ref'):
                ref=RecordingLab(SOURCE.read_bytes())
                setup(ref.c,og)
                lab.ref=ref
            old=lab.ref.run(mode,q)
            for field in ('encoder_parameters_hex','mode_record_hex','recordable_ms'):
                assert r[field]==old[field],(mode,og,q,field,old[field],r[field])
        results.append([mode,og,q,w,h,r['recordable_ms'],rates])
def ring(og,request,expected,guard=False):
    image=raw
    ctx=Context(raw)
    setup(ctx,og)
    if guard:ctx.word(0xd038eae4,0x52353247)
    # Follow the WI caller's argument through allocation request construction.
    # Supply the active pool base; stop before calling the OS allocator.
    for base in (0xC261EF24, 0xC18DB65C, 0xC261EDBC):
        ctx.map(base, 0x200)
    ctx.word(0xC261EF24 + 0x44, 0)
    ctx.word(0xC18DB65C + 12, 0)
    _, capacity, _, _, addr, _ = struct.unpack_from("<6I", image, 0x1136A94C - BASE)
    ctx.word(0xC261EDBC + 4 * 0x2D, addr)
    ctx.word(RAM, 2)
    result = []

    def intercept(u, a, size, user):
        if a == 0x100E4FB8:
            result.extend(struct.unpack("<4I", u.mem_read(u.reg_read(UC_ARM_REG_R0), 16)))
        u.reg_write(UC_ARM_REG_R0, 1)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for a in (0x101222E2, 0x100E4F1E, 0x10172F44, 0x100E4FB8, 0x10172F3E):
        ctx.u.hook_add(UC_HOOK_CODE, intercept, begin=a, end=a)
    (op,) = struct.unpack_from("<H", image, 0x100AE42E - BASE)
    if op >> 8 != 0x21 or not op & 255:
        raise ValueError("Unexpected slot count instruction")
    assert op&255==60
    ctx.call(0x101272AA, (RAM, request))
    if len(result) != 4:
        raise ValueError("No pool allocation request")
    base, total, slot, count = result
    if base != addr or total != slot * count or count != expected or total > capacity or slot % 1024:
        raise ValueError("2D capacity or alignment violation")
    return dict(og=og, request=request, guard=guard,base=base, total=total, capacity=capacity, slot=slot, count=count, free=capacity - total)


def stop(w,h,expected):
 from test_xb import Test
 t=Test.__new__(Test)
 t.c=c=Context(raw)
 c.map(0xc1890928,4)
 c.write(RAM+10,struct.pack('<HH',w,h))
 u=c.u
 u.reg_write(UC_ARM_REG_R4,0)
 u.reg_write(UC_ARM_REG_R5,RAM)
 u.reg_write(UC_ARM_REG_R6,1)
 t.run(0x100b2e42,0x100b2ed2,w)
 assert u.reg_read(UC_ARM_REG_R6)==expected
 u.reg_write(UC_ARM_REG_R4,1)
 t.run(0x100b2f48,0x100b2f6e,RAM)
 assert u.mem_read(0xc1890928,1)[0]==expected
 return [w,h,expected]
if __name__=='__main__':
 sys.path.insert(0,str(SOURCE.parents[1]))
 rings=[ring(30,60,48),ring(25,60,40,True),ring(0,60,40),ring(30,12,12),ring(25,60,40)]
 print(rings,flush=True)
 stops=[stop(*r) for r in [(3216,2160,2),(3840,2560,2),(3840,2160,2),(1920,1080,1),(1280,720,0)]]
 start(30);start(25);start()
 assert len(results)==36
 import lab
 m,mount=lab.prepare(False)
 modes=mount(lab.FRAME)
 menu=lab.og(m,modes)
 assert len(modes)==2
 print(stops,len(results),list(modes),menu)
 (HERE/'report/rec.json').write_text(json.dumps(dict(sha256=sha(raw),passed=True,start_gate=results,rings=rings,stop=stops,menu=list(modes),sustained_recording_tested=False),indent=2))
