import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from build_xd import *
sys.path.insert(0,str(WZ))
import build
build.EG=D/'out/EG1630XZ.BIN'
if '--xx' in sys.argv:build.EG=D.parent/'sd-menu-xx/out/EG1630XX.BIN'
build.HERE=HERE
from qemu_test import *
from build import SOURCE
def fat(path,files=None):
    # Avoid materialising gigabytes of unused virtual FAT32 on Windows.
    import sys
    if sys.platform=='win32':
        import ctypes,msvcrt
        from ctypes import wintypes as w
        import types
        class Sparse(type(path)):
            def open(self,mode):
                f=super().open(mode)
                ctl=ctypes.windll.kernel32.DeviceIoControl
                done=w.DWORD()
                if not ctl(w.HANDLE(msvcrt.get_osfhandle(f.fileno())),0x900c4,None,0,None,0,ctypes.byref(done),None):
                    f.close()
                    raise ctypes.WinError()
                def grow(size):
                    # CRT _chsize_s may explicitly write the entire zero gap.
                    f.seek(size-1)
                    f.write(bytes(1))
                    f.seek(0)
                    return size
                f.truncate=grow
                return f
        f=create_sd.create
        create=types.FunctionType(f.__code__,dict(f.__globals__,Path=Sparse),f.__name__,f.__defaults__)
    else: create=create_sd.create
    from fatmods import fill
    return fill(path,files,create_sd,create)
def run(case):
    mode='photo' if case=='photo' else 'movie'
    files={p.relative_to(D/'kit').as_posix():p.read_bytes() for p in (D/'kit/MODS').rglob('*') if p.is_file()}
    files['MODS/LOGS/']=b''
    if case=='new':files={k:v for k,v in files.items() if not k.endswith('.CFG')}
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
            for i in range(80):
                st=z50_input.selector_state(s)
                if st['setting_158e']==int(mode=='movie') and st['movie_switch']==(mode=='movie') and st['capture_mode'] and read(0xc201d9c8+0x42*12+4):break
                s.run_for(2)
            log['selector']=st
            log['initial']=state()
            print(case,st,state(),flush=True)
            for j in range(60):
                if state().get('work')==2:break
                s.run_for(2)
            log['before_injection']=state()
            print('autonomous',state(),flush=True)
            if mode=='movie' and not state():
                call(json.loads(FW.with_suffix('.json').read_text())['symbols']['wy_start'],0,0,0,0)
                s.run_for(12)
                log['explicit_worker_test']=state()
                print('after call',state(),flush=True)
            def mount(k,ctx,n):
                count=call(0x11e15178,k,ctx,0,0)
                assert count<=11,(k,hex(count))
                assert read(ctx+20,2)==n+count
                return [name(read(0xc201d9cc+12*read(read(ctx+12)+28*i))) for i in range(n,n+count)]
            log['root']=mount(0,0xc187bcf8,28) if mode=='movie' else mount(1,0xc187eae8,34)
            log['frame']=mount(4,0xc187bd58,13)
            log['after']=state()
            print(log,flush=True)
            assert st['setting_158e']==int(mode=='movie')
            if case=='blank':assert not log['root'] and not log['frame']
            if case in ('saved','new','ir'):
                assert 'VIDEO PROFILES' in log['root'] and log['frame']==['OG 3840x2560 25p','OG 3216x2160 30p']
            if case=='photo':assert 'VIDEO PROFILES' not in log['root'] and not log['frame']
            if case in ('saved','photo'):
                assert log['before_injection']['name']=='LUT07.Z3D'
                assert log['before_injection']['effect']==24
            if mode=='movie' and case=='saved':
                ctx=0xc187d0d8
                n=read(0x11d8936c+ctx-0xc187bd58+20,2)
                log['setup']=mount(2,ctx,n)
                print('SETUP',log['setup'],flush=True)
                assert 'PLAY DEBUG' in log['setup']
                assert s.remote.memory(0x11e12a80,128)==EG.read_bytes()[0x11e12a80-0x10020000:0x11e12b00-0x10020000]
                assert 'APPS' in log['setup'] and 'GAMES' in log['setup'] and 'LIVE GUIDES' in log['setup']
            if case=='bare':assert 'PLAY DEBUG' not in log['root']
            log['menu_passed']=True
        finally:
            (D/'report'/('two-'+EG.stem+'-'+case+'.json')).write_text(json.dumps(log,indent=2))
            s.close()
if __name__=='__main__':run(sys.argv[1])

