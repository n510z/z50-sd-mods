"""One saved XM packet and status. No writes to the camera, no live view, no REC."""
from read4 import *
from log_xl import camera,lc,read
import xm
def inspect():
    q=D/'report'/datetime.datetime.now().strftime('check-%Y%m%d-%H%M%S-%f')
    q.mkdir()
    print(q,flush=True)
    state={}
    with camera() as cam:
        info=cam.device_info()
        if info['model'].strip()!='Z 50' or info['version']!='V2.60':raise RuntimeError('Expected XM Z 50')
        c=lc.Cam(cam)
        b=c.prop(0x5001)
        if not b or b<30:raise RuntimeError(f'Charge battery ({b})')
        state.update(battery=b,mode=c.prop(0xd1a6),rec=read(cam,10))
        (q/'state.json').write_text(json.dumps(state,indent=2))
        if state['mode']!=1 or state['rec'][0]:raise RuntimeError('Need idle video mode')
        try:
            j=xm.journal(cam)
            (q/'journal.json').write_text(json.dumps(j,indent=2))
            state.update(enabled=True,calls=j['player_samples'])
        except RuntimeError as ex:
            state.update(enabled=None,error=str(ex))
        (q/'state.json').write_text(json.dumps(state,indent=2))
        print(state,flush=True)
        if not state.get('calls'):return
        data,h,a,b=monitor.receive(cam,0)
        (q/'player.pkt').write_bytes(data)
    (q/'header.json').write_text(json.dumps(h,indent=2))
    monitor.dashboard((h,a,b),caption='Nikon Z 50 / XM / PLAY 4').save(q/'compare.png')
    print(h['seq'],h['flags'],data[160:256].hex(),flush=True)
    try:rows=compare(data,refs(MOV))
    except ValueError as ex:print(ex);return
    (q/'results.json').write_text(json.dumps(rows,indent=2))
    print(rows)
if __name__=='__main__':inspect()
