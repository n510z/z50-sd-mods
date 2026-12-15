from pathlib import Path
import sys,json,struct,hashlib
D=Path(__file__).resolve().parent
for rel in ('../sd-menu-xe','../sd-menu-xb','../s174-tools','../../emulator/tools','../../emulator/emulator'):
 sys.path.append(str(D/rel))
from test_xe import ring,setup,RecordingLab,MODES,XD,Context,RAM,BASE
from test_xb import Test,UC_ARM_REG_R4
from s228_wide import plan
from s229_frect import fields
fw=(D/'out/EG1630XM.BIN').read_bytes()
W=plan('4096s')
tag=0x39303457
import test_xe
def setup_ring(ctx,og,guard,og25word):
 setup(ctx,og,guard,og25word)
 ctx.word(0xd038eae8,tag if wide else 0)
test_xe.setup=setup_ring
results={}
for og,wide in [(25,True),(25,False),(30,False),(0,False)]:
 k=str(og) if not wide else 'wide'
 res=results[k]={}
 r=test_xe.ring(fw,og,60,og==25)
 assert r['count']==(36 if wide else 48 if og==30 else 40),r
 assert int(r['slot'],16)==(0xe18c00 if wide else 0xeb4400 if og==25 else 0xc6cc00)
 res['ring']=r
 print(k,r,flush=True)
 t=Test.__new__(Test)
 t.c=c=Context(fw)
 setup(c,og)
 c.word(0xd038eae8,tag if wide else 0)
 for addr in [0xc18b2000,0xc18b3000,0xc18fa000]:c.map(addr,4096)
 for a,old,mask,v in fields(4240):c.word(a,old)
 row=fw[0x11e1e384-BASE:0x11e1e3a4-BASE]
 c.write(0xc18fa850,row)
 c.word(RAM+8,0x100)
 c.call(0x11e16af4,(RAM,))
 assert c.read_word(0xd038eae4)==(0x52353247 if og==25 else 0)
 if og==25:
    assert c.read_word(0xd038c000)==0x314d5250
    for kind,a,v,*_ in plan('4096s' if wide else 'guard')['profile']['ops']:
        if kind=='prm' and a!=0xa00:
            got=bytes(c.u.mem_read(0xd038c000+a,len(v)))
            assert got==v,(hex(a),[(j,y,z) for j,(y,z) in enumerate(zip(got,v)) if y!=z][:12])
        if kind=='ram':assert c.read_word(a)==v
    for a,old,mask,v in fields(4240):assert c.read_word(a)==(old&~mask|v if wide else old)
 for a,reg in [(0x11e18640,0),(0x11e1868c,4),(0x11e186d8,6)]:
    from unicorn.arm_const import UC_ARM_REG_R0
    t.run(a,a+0x3a)
    addr=c.u.reg_read(UC_ARM_REG_R0+reg)
    if og==25:assert bytes(c.u.mem_read(addr,320))==plan('4096s' if wide else 'guard')['geo'][0x23c:0x37c]
    else:assert addr==0x1136941c
 c.u.reg_write(UC_ARM_REG_R4,RAM+0x400)
 t.run(0x10127218,0x10127252)
 pitch,plane=struct.unpack('<HH',c.u.mem_read(RAM+0x41e,4))
 assert (pitch,plane)==((4240,2320) if wide else (3984,2576 if og==25 else 2176))
 c.word(RAM+8,0)
 c.call(0x11e16af4,(RAM,))
 for a,old,mask,v in fields(4240):assert c.read_word(a)==old
 assert not c.read_word(0xd038eae4) and not c.read_word(0xd038c000) and bytes(c.u.mem_read(0xc18fa850,32))==row
 res['pitch_plane']=[pitch,plane]
 res['rows']=[]
 lab=RecordingLab(fw)
 setup(lab.c,og)
 lab.c.word(0xd038eae8,tag if wide else 0)
 ref=RecordingLab(XD)
 setup(ref.c,og)
 for mode in (['4k'+str(og)] if og else list(MODES)):
    for q in (0,1,2):
        y=lab.run(mode,q)
        wh=struct.unpack_from('<HH',bytes.fromhex(y['mode_record_hex']))
        assert y['verdict']=='unknown_after_start_gate' and y['recordable_ms']>0,y
        assert wh==((4096,2304) if wide else (3216,2160) if og==30 else (3840,2560) if og==25 else (3840,2160) if mode.startswith('4k') else (1920,1080)),y
        if wide or og==30:
            assert y['bitrate_max_average_mbps']==y['encoder_max_average_mbps']==([72,60] if wide else [[144,120],[180,150],[72,60]][q]),y
        else:
            z=ref.run(mode,q)
            for f in ('mode_record_hex','encoder_parameters_hex','recordable_ms','files_per_recording'):
                assert y[f]==z[f],(f,mode,y[f],z[f])
        res['rows'].append([mode,q,*wh,y['bitrate_max_average_mbps'],y['verdict']])
results.update(sha256=hashlib.sha256(fw).hexdigest(),physical=False)
(D/'report/rec.json').write_text(json.dumps(results,indent=2))


