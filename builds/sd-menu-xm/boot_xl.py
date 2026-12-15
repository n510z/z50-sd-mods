import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'sd-menu-xl'))
from build_xd import *
sys.path.insert(0,str(WZ))
import build
build.EG=FW
build.HERE=HERE
from qemu_test import *
from build import SOURCE
def run(case):
    mode='photo' if case=='photo' else 'movie'
    files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
    files.update({p.name:p.read_bytes() for p in (HERE.parent/'sd-menu-xa/ir2').iterdir()})
    files.update({p.name:p.read_bytes() for p in (HERE/'out').glob('*') if p.suffix in ('.Z50','.LAB','.NKA')})
    if case=='bare':files.pop('PLAYDBG.NKA');files.pop('MOD06.Z50')
    if case=='blank': files={}
    elif case!='new':
        files.update({p.name:p.read_bytes() for p in (HERE/'report').glob('ZCLR*.CFG')})
    if case=='ir':del files['ZCLRB.CFG']
    log=dict(mode=mode,case=case,sha256=sha(EG.read_bytes()),files=len(files))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        local=d/EG.name
        shutil.copyfile(EG,local)
        fat(d/'sd.img',files)
        s=Session('xd',firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env(selector=mode))
        def read(a,n=4):return int.from_bytes(s.remote.memory(a,n),'little')
        def name(p):return s.remote.memory(p,26).split(b'\0')[0].decode()
        def state():
            if read(0xd0395ef0)!=0x314d4453:return {}
            p=read(0xd0395ef4)
            return dict(ptr=hex(p),work=read(p+0x1360),effect=read(p+0x1350),name=name(p+0xa78),attempt=read(p+0x135c),gen=read(p+0x1358),scan=read(p+0xb04))
        def call(a,*args):return rp.call_on(s,'02',a&~1,list(args),seconds=100)[0]
        try:
            s.run_to(0x100531bc,seconds=160)
            s.run_for(18)
            for i in range(25):
                st=z50_input.selector_state(s)
                if st['setting_158e']==int(mode=='movie') and st['movie_switch']==(mode=='movie') and read(0xc201d9c8+0x42*12+4):break
                s.run_for(2)
            log['selector']=st
            log['initial']=state()
            print(case,st,state(),flush=True)
            for j in range(10):
                if state().get('work')==2:break
                s.run_for(2)
            log['before_injection']=state()
            print('autonomous',state(),flush=True)
            if mode=='movie' and not state():
                call(json.loads(EG.with_suffix('.json').read_text())['symbols']['wy_start'],0,0,0,0)
                s.run_for(12)
                log['explicit_worker_test']=state()
                print('after call',state(),flush=True)

            import sys
            sys.path.insert(0,str(HERE.parent/'sd-menu-xm'))
            import probe_play
            probe_play.run(s,log,EG)
        finally:
            (HERE.parent/'sd-menu-xm/report/qemu-key-xl.json').write_text(json.dumps(log,indent=2))
            s.close()
run('saved')
