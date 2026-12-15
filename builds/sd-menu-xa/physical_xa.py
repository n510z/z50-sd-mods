import sys,time,json
from pathlib import Path
from read_xa import read_lut
sys.path.insert(0,str(Path('../../emulator/tools/z50_usb').resolve()))
from z50_ptp import WpdCamera
def take(label):
    folder=Path('report')/(time.strftime('physical-%Y%m%d-%H%M%S')+'-'+label)
    folder.mkdir()
    log={}
    def save(k,v):
        log[k]=v
        (folder/'status.json').write_text(json.dumps(log,indent=2))
        if isinstance(v,dict) and 'pages' in v:print(k,{n:d for n,d in v.items() if n!='pages'},[hex(d[0]) for d in v['pages'].values()],flush=True)
        else: print(k,v,flush=True)
    print(str(folder),flush=True)
    with WpdCamera() as c:
        info=c.device_info()
        assert (info['model'],info['version'])==('Z 50','V2.60')
        def props():
            out={}
            for p in (0xd1f0,0xd1a2,0xd1a6,0xd0a0,0xd0a7,0x5001):
                b,r=c.read(0x1015,(p,))
                if r[0]==0x2001 and b: out[hex(p)]=int.from_bytes(b,'little')
            return out
        before=props()
        save('before',before)
        save('initial',read_lut(c.send))
        assert before['0xd1a2'] in (0,1) and before.get('0xd0a7')==0 and log['initial']['movie']
        start=before['0xd1a2']==0
        if start:assert c.send(0x9201)[0]==0x2001
        try:
            for i,t in enumerate([0.8,1.4,2.0]):
                time.sleep(t)
                b,r=c.read(0x9203)
                off=b.find(b'\xff\xd8\xff')
                if off>=0:(folder/f'lv{i}.jpg').write_bytes(b[off:])
                save('live'+str(i),read_lut(c.send))
        finally:
            if start:save('end',hex(c.send(0x9202)[0]))
            time.sleep(.45)
            save('after',props())
        save('final',read_lut(c.send))
if __name__=='__main__':take(sys.argv[1])
