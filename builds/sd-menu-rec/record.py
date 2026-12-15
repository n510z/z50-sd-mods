"""Run S185 with a private firmware, emulator and card. Never write to a camera."""
import os, sys, json, tempfile
from datetime import datetime
from pathlib import Path
from build import HERE, EG, OUT, CARD, sha
lcd=sys.argv[1:]==['lcd']
os.environ['Z50_QEMU_BINARY']=str(OUT/('qemu-z50-rec-lcd.exe' if lcd else 'qemu-z50-rec.exe'))
from qemu_test import fat, rp
lab=HERE.parent/'s174-tools'
sys.path.insert(0,str(lab))
from s185_record import arguments

def apply(s, report):
    def call(a,*args):
        return rp.call_on(s,'02',a&~1,list(args),seconds=70)[0]
    sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
    p=call(0x10172348,16384,0)
    assert p and call(sy['sd_read_menu'],p)==21
    assert call(sy['sd_apply'],p+160+17*16)==0
    state=int.from_bytes(s.remote.memory(0xd0395ef4,4),'little')
    data=s.remote.memory(state+2676,17)
    print('ARM',hex(state),data,flush=True)
    assert data[4:].startswith(b'ARCTIC.Z3D\0')
    report['lut']=dict(state=hex(state),cube=data.hex(),method='ARM sd_apply via GDB')

def buttons(s,report,folder):
    from qemu_test import z50_input
    from PIL import Image
    sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
    log=report['lut']=dict(method='EXMCU only, read-only observations',events=[])
    def read(a,n=4): return int.from_bytes(s.remote.memory(a,n),'little')
    def send(name):
        event=z50_input.queue_mcu_key(s.device_options,name)
        log['events'].append(event)
        print(event,flush=True)
    def shot(tag):
        src=s.graphics/'gui-latest.ppm'
        if src.exists(): Image.open(src).save(folder/(('lcd-' if lcd else 'keys-')+tag+'.png'))
        print(tag,read(0xc182c574,1),hex(read(0xc182c324,2)),hex(read(0xc25565e8,8)),flush=True)
    def stop(pc):
        if isinstance(pc,str): pc=sy[pc]
        s.run_to(pc&~1,seconds=90)
        log['events'].append(hex(pc&~1))
        print('reached',hex(pc),flush=True)
    shot('lv')
    send('i')
    stop(0x10396536)
    s.run_for(3)
    shot('tile')
    assert read(0xc182c324,2)==0x3500 and read(0xc202ac4c+2*read(0xc18326f8),2)==6
    for attempt in range(5):
        assert read(0xc182c574,1)==3 and read(0xc182c324,2)==0x3500
        assert read(0xc202ac4c+read(0xc18326f8)*2,2)==6
        send('ok')
        try:
            s.run_to(sy['sd_tile_ok']&~1,seconds=16)
            log['events'].append(hex(sy['sd_tile_ok']&~1))
            print('tile OK dispatched',flush=True)
            stop('sd_menu')
            try:
                s.run_to(sy['sd_live_keys']&~1,seconds=23)
                log['events'].append(hex(sy['sd_live_keys']&~1))
                break
            except RuntimeError as e:
                if 'Checkpoint not reached' not in str(e): raise
                print('picker status',hex(read(0xd0395ee0)),hex(read(0xd0395ee4)),hex(read(0xd0395ee8)),flush=True)
                if read(0xd0395ee0): raise
                if attempt==4: raise
        except RuntimeError as e:
            if 'Checkpoint not reached' not in str(e) or attempt==4: raise
            shot('retry'+str(attempt))
    def step():
        stop(int(s.remote.registers()['r14'],16))
        stop('sd_live_keys')
    step()
    shot('first')
    send('right')
    for j in range(10):
        step()
        if read(0xc25565e8)&128: break
    assert read(0xc25565e8)&128
    step()
    for _ in range(10):
        if not (read(0xc25565e8)&128): break
        step()
    assert not (read(0xc25565e8)&128)
    step()
    shot('second')
    send('ok')
    stop(0x11e179dc)
    state=read(0xd0395ef4)
    assert state and read(state+2676)
    assert s.remote.memory(state+2680,11)==b'ARCTIC.Z3D\0'
    log['state']=hex(state)
    print('ARCTIC committed',flush=True)
    s.run_for(4)
    shot('saved')
    if read(0xc182c574,1)==3:
        send('i')
        s.run_for(6)
        shot('returned')
    assert read(0xc182c574,1)==0

def record(mode):
    assert mode in ('arm','keys','lcd','off')
    src=lab/'s174_trace.py'
    text=src.read_text(encoding='utf8')
    def change(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    change("'Z50_H264_',","'Z50_REC_', 'Z50_H264_',")
    change("fw = ROOT/'mv10/apps/out/usbw/EG1630WI.BIN'",'fw = selected_fw')
    # The base image is entirely generated. Recreate its small FAT and
    # files directly in the disposable working directory instead of a 4 GiB copy.
    change("card = session_z50.sd_copy(args.image, 'trace') if writable_copy else args.image",
           "card = Path(work)/'lut-writable.img'\n        create_fat(card)")
    if mode!='off':
        old="            if not next_key and report.get('ready_points'):"
        change(old,"""            if not next_key:
                paused=[addr for addr in points if r.command(f'z0,{addr:x},2')=='OK']
                select_cube(s,report)
                for addr in paused: bp('Z',addr)
"""+old)
    folder=Path(tempfile.gettempdir())/('z50-rec-'+mode+'-'+datetime.now().strftime('%H%M%S'))
    print(folder,flush=True)
    if sha(EG.read_bytes())!=json.loads(EG.with_suffix('.json').read_text())['sha256']:
        raise ValueError('EG build mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        card=Path(tmp)/'card.img'
        fat(card)
        fw=Path(tmp)/EG.name
        fw.write_bytes(EG.read_bytes())
        opts=arguments(card,folder,datetime.now().isoformat(timespec='seconds'),False,True,12,True,False,True)
        opts+=['--device','Z50_REC_CAPTURE='+str(folder/'first.nv12')]
        if lcd: opts+=['--device','Z50_REC_LCD_DMA=1']
        opts[opts.index('--ready-timeout')+1]='340'
        if mode in ('keys','lcd'): opts[opts.index('--seconds')+1]='900'
        sys.argv=[str(src),*opts]
        from functools import partial
        select=partial(buttons,folder=folder) if mode in ('keys','lcd') else apply
        exec(compile(text,str(src),'exec'),dict(__file__=str(src),__name__='__main__',
             selected_fw=fw, create_fat=fat, select_cube=select))

    trace=json.loads((folder/'trace.json').read_text())
    if not list(folder.glob('*.mov')):
        raise RuntimeError('No MOV written. See '+str(folder/'trace.json'))
    print('FAT movie',trace['fat']['movies'][0]['path'],flush=True)

if __name__=='__main__':
    record(sys.argv[1] if len(sys.argv)>1 else 'arm')
