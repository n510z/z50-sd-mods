# SPDX-License-Identifier: GPL-3.0-or-later
"""Unicorn checks of XE against XD: ring slots, recorder rows, LV rectangle, pool map."""
import sys,struct,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'emulator/emulator'))
sys.path.insert(0,str(ROOT/'emulator/tools'))
from recording_lab import RecordingLab,MODES
from z50_native import Context,RAM
from unicorn.arm_const import *
from unicorn import UC_HOOK_CODE
import capstone
BASE=0x10020000
XE=(HERE/'out/EG1630XE.BIN').read_bytes()
XD=(HERE.parent/'sd-menu-xd/out/EG1630XD.BIN').read_bytes()
STOCK=(ROOT/'emulator/firmware/extracted/z50-eg-stock.bin').read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def setup(c,og,guard=False,og25word=None):
    for a in (0xd0395000,0xd038e000,0xd038c000,0xc24df000,0xc24e9000,0xc18c0000,0xc1816000):
        try:c.map(a,4096)
        except Exception:pass
    c.word(0xc24df5f4,1)
    if og:
        c.word(0xd0395ec0,0x3154474f); c.word(0xd0395ec4,0x3154474f)
        if og==25 and og25word is not False:c.word(0xd038eae0,0x3532474f)
        c.write(0xc24e96fc,struct.pack('<III',2,4 if og==30 else 5,0))
    if guard:c.word(0xd038eae4,0x52353247)
def ring(raw,og,request,guard=False,state=2,og25word=None):
    ctx=Context(raw); setup(ctx,og,guard,og25word)
    for base in (0xC261EF24,0xC18DB65C,0xC261EDBC):ctx.map(base,0x200)
    ctx.word(0xC261EF24+0x44,0); ctx.word(0xC18DB65C+12,0)
    _,capacity,_,_,addr,_=struct.unpack_from('<6I',raw,0x1136A94C-BASE)
    ctx.word(0xC261EDBC+4*0x2D,addr)
    ctx.word(RAM,state)
    res=[]
    def ic(u,a,size,user):
        if a==0x100E4FB8: res.extend(struct.unpack('<4I',u.mem_read(u.reg_read(UC_ARM_REG_R0),16)))
        u.reg_write(UC_ARM_REG_R0,1); u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for a in (0x101222E2,0x100E4F1E,0x10172F44,0x100E4FB8,0x10172F3E):
        ctx.u.hook_add(UC_HOOK_CODE,ic,begin=a,end=a)
    ctx.call(0x101272AA,(RAM,request))
    base,total,slot,count=res
    assert base==addr and total==slot*count and total<=capacity and slot%1024==0
    return dict(og=og,guard=guard,state=state,request=request,count=count,slot=hex(slot),total=hex(total),capacity=hex(capacity),end=hex(base+capacity))
def pools(raw):
    out=[]
    for a in range(0x1136a000,0x1136b100,4):
        w=struct.unpack_from('<6I',raw,a-BASE)
        if w[5] in (0x700,0x701) and 0x80000000<=w[4]<0xff000000 and w[1] and w[0] in (0x8,0x10,0x1c,0x20,0x38,0x40,0x44,0x48,0x50,0x68,0x80,0xd98):
            out.append((a,w[4],w[4]+w[1]))
    return out
def main():
    log={'sha256':sha(XE),'xd_sha256':sha(XD)}
    # 1. ring slots
    rings=[ring(XE,0,60),ring(XE,30,60),ring(XE,25,60),ring(XE,25,60,True),ring(XE,0,60,True),ring(XE,30,12),ring(XE,0,60,state=1)]
    assert [r['count'] for r in rings]==[55,55,40,40,40,12,60],rings
    log['rings']=rings
    # 2. 4K-movie pool group must not overlap after the move: ring, 0x1b, 0xb8821000 pool, 0xbb821000
    r_end=0x8af00000+struct.unpack_from('<I',XE,0x1136a950-BASE)[0]
    b1b=struct.unpack_from('<I',XE,0x1136a0f8-BASE)[0]
    assert r_end==b1b==0xb5a85000 and b1b+0x2d9c000==0xb8821000
    log['layout']=dict(ring=['0x8af00000',hex(r_end)],pool_1b=[hex(b1b),hex(b1b+0x2d9c000)],next='0xb8821000')
    # 3. recorder rows: OG30 = stock UHD rate pairs at 3216x2160, all other modes == XD
    rows=[]
    for og in (0,30,25):
        for mode in (['4k30'] if og==30 else ['4k25'] if og==25 else list(MODES)):
            for q in range(3):
                labs=[]
                for raw in (XE,XD,STOCK):
                    lab=RecordingLab(raw); setup(lab.c,og)
                    labs.append(lab.run(mode,q))
                e,d,s=labs
                assert e['verdict']=='unknown_after_start_gate',e
                w,h=struct.unpack_from('<HH',bytes.fromhex(e['mode_record_hex']))
                if og==30:
                    # same three pairs as UHD 30p of this image (S11 rates), not the XD cap
                    uhd=RecordingLab(XE); setup(uhd.c,0); u=uhd.run('4k30',q)
                    assert (w,h)==(3216,2160)
                    assert e['bitrate_max_average_mbps']==u['bitrate_max_average_mbps']==e['encoder_max_average_mbps'],(e,u)
                    assert e['bitrate_max_average_mbps']!=d['bitrate_max_average_mbps'] or q==2
                else:
                    for f in ('mode_record_hex','encoder_parameters_hex','recordable_ms','files_per_recording'):
                        assert e[f]==d[f],(mode,og,q,f)
                rows.append([mode,og,q,w,h,e['bitrate_max_average_mbps'],e['recordable_ms']])
    log['rows']=rows
    # 4. LV rectangle 720x442 -> 720x480 regardless of sensor request (XB behaviour)
    c=Context(XE)
    c.map(0xc18fae0c&~0xfff,4096)
    lv=[]
    for state in (0,3,5,9):
        c.word(0xc18fae0c,state)
        c.write(RAM,struct.pack('<4H',0,38,720,442))
        c.u.reg_write(UC_ARM_REG_R4,RAM)
        c.u.emu_start(0x11e15f5a|1,0x11e15f6e,count=20)
        got=struct.unpack('<4H',c.u.mem_read(RAM,8))
        assert got==(0,0,720,480),got
        lv.append([state,got])
    log['lv_rect']=lv
    # 5. the edited sites, disassembled
    cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
    meta=json.loads((HERE/'out/EG1630XE.json').read_text())
    a=meta['symbols']['xe_ring']
    log['ring_code']=['%x %s %s'%(i.address,i.mnemonic,i.op_str) for i in cs.disasm(XE[a-BASE:a-BASE+80],a)][:26]
    log['passed']=True
    log['camera_verified']=False
    (HERE/'report').mkdir(exist_ok=True)
    (HERE/'report/xe.json').write_text(json.dumps(log,indent=2))
    print(json.dumps({k:log[k] for k in ('rings','layout','lv_rect')},indent=1))
    print('rows',len(rows),'OG30',[r for r in rows if r[1]==30])
if __name__=='__main__':main()
