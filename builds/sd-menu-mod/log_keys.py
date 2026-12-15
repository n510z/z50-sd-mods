"""Boot the lab camera and select LOG 12 using the ordinary i tile and EXMCU keys."""
import json,os,sys
from functools import partial
if __name__=='__main__':sys.argv[1:]=['lcd']
import record
from build import HERE,EG,CARD,sha
class Done(Exception):pass

def finish(s,log,send,step,stop,read):
    from PIL import Image
    import numpy as np
    def snap(tag):
        with Image.open(s.graphics/'gui-latest.ppm') as img:
            img.save(HERE/'report'/('keys-log12-'+tag+'.png'))
            return np.array(img.convert('RGB'),dtype=int)
    def press(name,mask):
        send(name)
        for n in range(18):
            step()
            if read(0xc25565e8)&mask:break
        assert read(0xc25565e8)&mask,name
        step()
        for n in range(16):
            if not read(0xc25565e8)&mask:break
            step()
        assert not read(0xc25565e8)&mask
        for n in range(3):step()
    for tag in ('off','log10','flat'):
        press('right',128)
        flat=snap(tag)
    press('down',16)
    dev=snap('developed')
    send('ok')
    stop(0x11e179dc)
    state=read(0xd0395ef4)
    flag=read(state+8)
    assert flag in (5,6) and read(state+12)==1 and not read(state+2676)
    curve=s.remote.memory(state+16+1252*((flag-1)&1)+16,410)
    assert curve==(CARD/'LOG12.NKC').read_bytes()[16:426]
    s.run_for(5)
    if read(0xc182c574,1)==3:
        send('i')
        s.run_for(7)
    assert not read(0xc182c574,1) and not read(0xc24dfb0c)
    snap('returned')
    log.update(sha256=sha(EG.read_bytes()),profile='LOG12',curve_sha256=sha(curve),
               assist=True,change=float(abs(flat[220:255]-dev[220:255]).mean()),passed=True)
    assert log['change']>10
    (HERE/'report/keys-log12.json').write_text(json.dumps(log,indent=2))
    print('LOG12 ready',log['change'],flush=True)
    raise Done()
if __name__=='__main__':
    record.buttons=partial(record.buttons,continuation=finish)
    os.environ['Z50_RETRY_PRE_LV']='1'
    for attempt in range(3):
        try:record.record('lcd')
        except record.StartupStalled:
            if attempt==2:raise
        except Done:break

