"""Run S185 with a private firmware, emulator and card. Never write to a camera."""
import os, sys, json, tempfile
from datetime import datetime
from pathlib import Path
from build import HERE, EG, OUT, CARD, sha
lcd=sys.argv[1:]==['lcd']
os.environ['Z50_QEMU_BINARY']=str(OUT/'monitor'/'qemu-z50-rec-lcd.exe' if lcd else HERE.parent/'sd-menu-rec/out'/'qemu-z50-rec.exe')
from qemu_test import fat, rp
lab=HERE.parent/'s174-tools'
sys.path.insert(0,str(lab))
from s185_record import arguments

def apply(s, report):
    from looks import LOOKS
    stem=os.environ.get('Z50_MOD_LOOK','ARCTIC')
    if stem not in ('ARCTIC','SUNSET',*LOOKS):raise ValueError(stem)
    filename=(stem+'.Z3D').encode('ascii')+bytes(1)
    def call(a,*args):
        return rp.call_on(s,'02',a&~1,list(args),seconds=70)[0]
    sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
    p=call(0x10172348,24000,0)
    assert p
    pages=call(sy['sd_read_menu'],p)
    print('SD pages',pages,flush=True)
    assert 1<pages<=12
    rows=int.from_bytes(s.remote.memory(p,4),'little')
    for i in range(11,rows):
        addr=p+256+i*20
        arg=int.from_bytes(s.remote.memory(addr+4,4),'little')
        found=s.remote.memory(arg,13).split(bytes(1))[0]
        print('SD row',i,found,flush=True)
        if found==filename[:-1]: break
    else: raise RuntimeError(stem+' missing')
    assert call(sy['sd_apply'],addr)==0
    state=int.from_bytes(s.remote.memory(0xd0395ef4,4),'little')
    data=s.remote.memory(state+2676,17)
    print('ARM',hex(state),data,flush=True)
    assert data[4:].startswith(filename)
    report['lut']=dict(state=hex(state),cube=data.hex(),method='ARM sd_apply via GDB')

def buttons(s,report,folder,continuation=None):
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
    # Allow the two guest DMA banks and the OSD scan to complete.
    for _ in range(5): step()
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
    for _ in range(4): step()
    shot('second')
    if continuation:
        return continuation(s,log,send,step,stop,read)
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

def after_record(s,report,points,folder):
    # The recorder has already reached its two idle Live View samples.
    # Remove any remaining observer stops before sending the next UI keys.
    from qemu_test import z50_input
    from PIL import Image
    out=dict(sha256=sha(EG.read_bytes()),events=[])
    report['after_record']=out
    def read(addr):return int.from_bytes(s.remote.memory(addr,4),'little')
    try:
        for a in set(points)|set(report.get('ready_points',[]))|set(report.get('stop_points',[])):
            if isinstance(a,int):s.remote.command(f'z0,{a:x},2')
        def key(k,delay):
            out['events'].append(z50_input.queue_mcu_key(s.device_options,k))
            s.run_for(max(8,delay))
            print('after record',k,hex(read(0xd0395ee0)),hex(read(0xc24dfb0c)),flush=True)
        key('menu',9)
        for _ in range(4):
            key('left',5)
            if read(0xd0395ee0):break
        s.run_for(4)
        def shot(label):
            src=s.graphics/'gui-latest.ppm'
            im=Image.open(src).convert('RGB')
            im.save(HERE/'report'/('post-'+label+'.png'))
            # Detect the yellow SD icon in the bottom category.
            r,g,b=im.getpixel((5,365))
            return r>170 and g>130 and b<120
        out['visible']=shot('tabs')
        if out['visible']:
            key('up',4)
            key('ok',5)
            out['guides']=shot('guides')
            key('left',4)
            out['back']=shot('back')
        out['error_mask']=read(0xc24dfb0c)
        out['passed']=out['visible'] and out.get('guides') and out.get('back') and not out['error_mask']
    except Exception as exc:
        out['error']=repr(exc)
        out['passed']=False
    (HERE/'report/post-record.json').write_text(json.dumps(out,indent=2))
    print('after_record',out['passed'],flush=True)

class StartupStalled(RuntimeError):
    pass

def stalled_before_lv(samples):
    # A slow session is OK. Only abort a growing pre-LV backlog before the
    # first key, when no frame was acknowledged and the mode never changed.
    if len(samples)!=3 or samples[-1]['t']-samples[0]['t']<7:
        return False
    if all(e.get('error_mask')==0x20000 and not e.get('rec_state') for e in samples):
        return True
    if not all(e['name']=='sample' and e['mode']==2 and e['cap_sm']==1
               and e['allocated']==e['submitted']==e['stop_count']==1
               and not any(e.get(k) for k in ('stop_acks','ready','rec_state','key_request','armed_for_keys'))
               for e in samples):
        return False
    a,b,c=(e['fe_pending'] for e in samples)
    return 0<a<b<c and c>=1024 and c-a>=48

def record(mode):
    assert mode in ('arm','keys','lcd','off')
    src=lab/'s174_trace.py'
    text=src.read_text(encoding='utf8')
    def change(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    change("'Z50_H264_',","'Z50_MOD_', 'Z50_REC_', 'Z50_H264_',")
    change("fw = ROOT/'mv10/apps/out/usbw/EG1630WI.BIN'",'fw = selected_fw')
    # The base image is entirely generated. Recreate its small FAT and
    # files directly in the disposable working directory instead of a 4 GiB copy.
    change("card = session_z50.sd_copy(args.image, 'trace') if writable_copy else args.image",
           "card = Path(work)/'lut-writable.img'\n        create_fat(card)")
    change("r.sock.settimeout(45 if report.get('record_seconds') else 10)", "r.sock.settimeout(135 if report.get('record_seconds') else 10)")
    if os.environ.get('Z50_MOD_CHECK_RETURN')=='1':
        anchor="            observe(s, args.seconds, {} if args.free else points, report, fixture)"
        change(anchor,anchor+"\n            post_record(s,report,points)")
    if os.environ.get('Z50_RETRY_PRE_LV')=='1':
        anchor='            if stalled_start(startup_samples):'
        change(anchor,"            if stalled_before_lv(startup_samples):\n                report['startup_backlog_s']=item['t']\n                return\n"+anchor)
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
        opts[opts.index('--seconds')+1]='900'
        sys.argv=[str(src),*opts]
        from functools import partial
        select=partial(buttons,folder=folder) if mode in ('keys','lcd') else apply
        exec(compile(text,str(src),'exec'),dict(__file__=str(src),__name__='__main__',
             selected_fw=fw, stalled_before_lv=stalled_before_lv, create_fat=fat, select_cube=select,post_record=partial(after_record,folder=folder)))

    trace=json.loads((folder/'trace.json').read_text())
    if (trace.get('startup_backlog_s') or trace.get('ready_timed_out')) and not any(
            'key_request' in e for e in trace['events']):
        print('Startup stalled before first key',folder,flush=True)
        raise StartupStalled(str(folder))
    if not list(folder.glob('*.mov')):
        raise RuntimeError('No MOV written. See '+str(folder/'trace.json'))
    print('FAT movie',trace['fat']['movies'][0]['path'],flush=True)

if __name__=='__main__':
    record(sys.argv[1] if len(sys.argv)>1 else 'arm')
