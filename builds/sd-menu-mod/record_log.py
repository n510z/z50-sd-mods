"""Use the actual SD parser and action functions on CPU02. REC, STOP via EXMCU."""
import sys,os
sys.argv[1:]=['lcd']
import record
from build import HERE,OUT,EG,sha
from PIL import Image
import json
os.environ['Z50_QEMU_BINARY']=str(OUT/'monitor'/'qemu-z50-rec-lcd.exe')
def profile(s,report,folder):
    def call(a,*args):
        return record.rp.call_on(s,'02',a&~1,list(args),seconds=90)[0]
    def read(a):return int.from_bytes(s.remote.memory(a,4),'little')
    sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
    p=call(0x10172348,24000,0)
    assert p and 1<call(sy['sd_read_menu'],p)<=12
    rows={}
    for i in range(11,read(p)):
        addr=p+256+i*20
        label=s.remote.memory(read(addr),26).split(bytes(1))[0].decode()
        rows[label]=addr
    def apply(label):
        assert call(sy['sd_apply'],rows[label])==0
        print('Applied',label,flush=True)
    def shot(tag):
        s.run_for(6)
        with Image.open(s.graphics/'gui-latest.ppm') as im:
            im.save(HERE/'report'/('mon-'+tag+'.png'))
            im.save(folder/('mon-'+tag+'.png'))
        print('shot',tag,flush=True)
    shot('original')
    apply('INFRARED VIBES')
    shot('infrared')
    apply('LOG 10')
    apply('ORIGINAL')
    state=read(0xd0395ef4)
    assert read(state+8) in (5,6) and not read(state+12) and not read(state+2676)
    bank=read(state+8)
    curve=s.remote.memory(state+16+1252*((bank-1)&1)+16,410)
    shot('flat')
    apply('DEVELOPED')
    assert read(state+8)==bank and read(state+12)==1 and not read(state+2676)
    assert curve==s.remote.memory(state+16+1252*((bank-1)&1)+16,410)
    shot('developed')
    apply('SPIRAL LOWER RIGHT')
    shot('spiral')
    assert read(state+3816)==9 and read(state+3820)==1
    report['lut']=dict(method='ARM sd_apply via GDB, EXMCU REC twice',profile='LOG10',assist=True,
                       curve_sha256=sha(curve),active=bank,state=hex(state))
    print(report['lut'],flush=True)
if __name__=='__main__':
    record.buttons=profile
    for attempt in range(4):
        try:
            record.record('lcd')
            break
        except record.StartupStalled:
            if attempt==3:raise

