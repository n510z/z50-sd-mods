import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"sd-menu-xm-play4"))
from read4 import *
D=Path(__file__).resolve().parent
import test_pixels as t
from test_pixels import SD,DBG,KEY,DPB
import tempfile,shutil
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR
real=t.service
menu=[];ticks=[];packets=[]
def tick(u,pc,n,param):
    if pc!=0x10036094:return real(u,pc,n,param)
    c=t.c
    if menu:
        a,b=menu.pop(0)
        c.word(KEY,a);c.word(KEY+4,b)
    else:
        i=len(ticks);ticks.append(i)
        if mode=='packets':
            # Simulate periodic XM capture while the NKA is asleep. Only the
            # fields touched by XM capture change. Keep the reserved header.
            if i==0:c.word(SD+0x1688,1)
            if i==1:c.word(SD+0x1688,0)
            if i in (0,3,5,7):
                r=packets[(0,3,5,7).index(i)]
                c.word(DBG+4,struct.unpack_from('<I',r,4)[0])
                c.write(DBG+128,r[:160]);c.write(DBG+384,r[256:])
                c.word(DBG+8,0x4b584746)
        elif mode=='rec':c.word(0xc1816a40,1)
        elif mode!='timeout':raise AssertionError('polling without arm')
    u.reg_write(t.UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
def ui(keys):
    ticks.clear()
    menu[:]=[(0,0)]+keys+[(0,0),(0,0x8000)]
    assert t.c.call(t.entry,(0x11e17aac,0,0),limit=16000000)==0 and not menu
    t.c.word(KEY+4,0);t.c.word(KEY,0)
ok=[(0,1),(0,0)]
right=[(128,0),(0,0)]
mode='off'
t.service=tick
with tempfile.TemporaryDirectory() as td:
    t.D=Path(td)
    (t.D/'out').mkdir()
    for path in [XM/'out/MOD06.Z50',D/'out/PLAYDBG.NKA']:shutil.copyfile(path,t.D/'out'/path.name)
    t.test_mount();t.load()
c=t.c
c.word(0xc1816a40,0)
t.t.test(3840,2560)
t.request(0,0xa001,expect_begin=False)
ui(right)
assert not ticks and not c.read_word(SD+0x1684)
ui(ok+right+right)
assert not ticks and c.read_word(SD+0x1684)==DBG
with av.open(str(MOV)) as src:
    for i,fr in enumerate(src.decode(video=0),1):
        if i>12:break
        if i in (1,4,8,12):
            z=fr.planes[0]
            y=np.frombuffer(z,np.uint8).reshape(-1,z.line_size)[:2560,:3840].copy()
            if i>1:
                y[2184:,512:]=y[:376,:3328]
                y[2188:,:512]=y[:372,3328:]
            c.write(DPB+0xe10000,y.tobytes())
        t.screen(t.t,3840,2560,(720,480),slot=1)
        if i in (1,4,8,12):
            packet=t.request(0)
            assert packet[160:256]==bytes(96) and packet[256:6400]==y[20::40,20::40].tobytes()
            packets.append(packet)
ui(ok)
assert not any(t.u.mem_read(DBG,0x5000))
mode='timeout'
ui(ok+right)
assert len(ticks)==3000
mode='rec'
ui(right)
assert len(ticks)==1
c.word(0xc1816a40,0)
mode='packets'
ui(right)
assert len(ticks)==8 and not c.read_word(SD+0x1688)
raw=t.request(0)
assert raw[:160]==packets[-1][:160] and raw[256:]==packets[-1][256:]
assert not any(t.u.mem_read(DBG+0x4600,2048))
c.word(DBG+4,15)
t.screen(t.t,3840,2560,(720,480),slot=1)
after=t.request(0)
assert after[160:256]==raw[160:256] and after[4]==16
mode='off'
ui(ok)
assert not ticks and not c.read_word(SD+0x1684) and not any(t.u.mem_read(DBG,0x5000))
t.request(0,0xa001,expect_begin=False)
ref=refs(MOV)
assert len(np.unique(ref[0][:,:10],axis=0))==51
res=compare(after,ref)
print(res)
assert [r['frame'] for r in res]==[1,4,8,12]
assert [r['result'] for r in res]==['clean','repeat','repeat','repeat']
# A second watch: replay the previously saved packet unaltered as
# the final observation. The menu, packer and transfer still run in ARM.
physical=XM/'report/play-20261216-091727/player-ram-094613-485676/player.pkt'
original=physical.read_bytes()
assert hashlib.sha256(original).hexdigest()=='4656c5c8dfe355f5d31f12c7139c3bfedc703a1f5430ccccf8b63528ebbcffee'
assert original[160:256]==bytes(96)
packets[-1]=original
mode='packets'
ui(ok+right)
replay=t.request(0)
assert replay[:160]==original[:160] and replay[256:]==original[256:]
last=compare(replay,ref)[-1]
print('Saved XM packet replay',last)
assert last['frame']==51 and last['kind']=='P' and last['result']=='repeat' and last['call']==52
mode='off'
ui(ok)
partial=bytearray(raw)
struct.pack_into('<I',partial,164,1)
assert len(compare(partial,ref))==1
partial[170]^=255
assert compare(partial,ref)[0]['result']=='uncertain'
for bad in [bytes(96),struct.pack('<II',0x31503458,5)+bytes(88),raw[160:168]+bytes(88)]:
    try:list(extract(raw[:160]+bad+raw[256:]))
    except ValueError:pass
    else:raise AssertionError('invalid signature accepted')
(D/'report/emulated.pkt').write_bytes(after)
(D/'report/test.json').write_text(json.dumps(dict(physical=False,sha256=hashlib.sha256((D/'out/PLAYDBG.NKA').read_bytes()).hexdigest(),
    scope='XM and NKA Thumb instructions, synthetic RTOS timing, PTP callbacks without USB hardware. Real MOV luma with injected repeat in P frames only.',
    menu=True,disarm=True,timeout=3000,rec_exits=True,lock_contention=True,off_clears=True,latest_preserved=True,signatures_survive_capture=True,clip_frames_unique=51,results=res,replayed_physical_input=last,partial=True,wrong_scene_rejected=True),indent=2))
print('PASS')
