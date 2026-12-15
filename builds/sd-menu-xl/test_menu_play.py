from pathlib import Path
import sys,struct,json
D=Path(__file__).resolve().parent
sys.path.insert(1,str(D.parent/'sd-menu-xd'))
import build_xd,lab,test_play
from test_play import Test,screen,tkhd,DPB,MOV,SLOTS,POOL
from lab import FRAME
class Test(test_play.Test):
 def __init__(self,firmware):
  super().__init__(firmware)
  self.c.map(0xd0395000,4096)
  self.c.map(0xc24df000,4096)

from hashlib import sha256
fw=(D/'out/EG1630XL.BIN').read_bytes()
report=dict(sha256=sha256(fw).hexdigest(),camera_verified=False,play=[],menu=[])
def menu():
 m,mount=lab.prepare(False)
 m.files['A:\\MOD01.Z50']=(D/'out/MOD01.Z50').read_bytes()
 frame=mount(FRAME)
 assert list(frame)==['OG 3840x2560 25p','OG 3216x2160 30p','WIDE 4096x2304 25p']
 rows=list(frame.items())
 lab.og(m,{})
 for n in (2,1,2,0,1):
    name,fn=rows[n]
    m.call(fn)
    assert m.sets[-1]==(2,4 if n==1 else 5,0)
    assert m.word(0xd038eae8)==(0x39303457 if n==2 else 0)
    assert m.word(0xd038eae0)==(0 if n==1 else 0x3532474f)
    report['menu'].append(name)
 m.word(0xc1816a40,1)
 count=len(m.sets)
 m.call(rows[2][1])
 assert m.word(0xd038eae8)==0 and len(m.sets)==count
 m.word(0xc1816a40,0)
 m.files['A:\\MOD01.Z50']+=b'\n# changed'
 m.call(rows[2][1])
 assert not m.word(0xd038eae8) and len(m.sets)==count
 m.files['A:\\MOD01.Z50']=(D/'out/MOD01.Z50').read_bytes()
 del m.files['A:\\OG30.LAB']
 assert list(mount(FRAME))==[rows[0][0],rows[2][0]]
 print('menu ok',flush=True)
def play():
 t=Test(fw)
 c=t.c
 ref=Test((D.parent/'sd-menu-xd/out/EG1630XD.BIN').read_bytes())
 for wh in [(3840,2560),(3840,2160),(4096,2304),(3216,2160),(1920,1080),(1280,720),(3840,2560)]:
    w,h=wh
    for restart in (False,True):
        c.write(MOV+4,struct.pack('<II',w,h))
        c.call(0x104f1934)
        initial=bytes(c.u.mem_read(SLOTS,52))
        v=t.test(w,h,restart)
        assert initial==bytes(c.u.mem_read(SLOTS,52)),wh
        assert v['codec_uv']==v['screen_uv']
        if h in (2304,2560):
            assert v['slots']==10 and v['codec_uv']==w*h and v['step']==w*h*3//2
            for slot in range(10):
                data=screen(t,w,h,v['lcd'][:2],slot)
                assert data[:4]==[w,h,w,w*h]
                if h==2560:
                    for stale in (3216,3840):assert screen(t,stale,2160,v['lcd'][:2],slot)==data
        if w!=4096:assert ref.test(w,h,restart)==v
        report['play'].append(v)
 for name,info in json.loads((D.parent/'sd-menu-xd/report/movies.json').read_text()).items():
    assert tkhd(t,info['header'])==info['size']==info['avc1']
    t.test(*info['size'])
 for off in (0xa4,0x54,0):
    p=POOL+2*0xac+off
    saved=c.read_word(p)
    c.word(p,saved-1)
    for wh in [(4096,2304),(3840,2560)]:t.test(*wh,broken=True)
    c.word(p,saved)
 print('play ok',flush=True)
if __name__=='__main__':
 menu()
 play()
 report['passed']=True
 (D/'report/menu-play.json').write_text(json.dumps(report,indent=2))
