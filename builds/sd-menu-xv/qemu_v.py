import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from build_xd import *
sys.path.insert(0,str(WZ))
import build
build.EG=D/'out/EG1630XV.BIN'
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
                assert 'VIDEO PROFILES' in log['root'] and len(log['frame'])==3 and 'WIDE 4096x2304 25p' in log['frame']
            if case=='photo':assert 'VIDEO PROFILES' not in log['root'] and not log['frame']
            if case in ('saved','photo'):
                assert log['before_injection']['name']=='IRVIBES.Z3D'
                assert log['before_injection']['effect']==24
            if mode=='movie' and case=='saved':
                ctx=0xc187d0d8
                n=read(0x11d8936c+ctx-0xc187bd58+20,2)
                log['setup']=mount(2,ctx,n)
                print('SETUP',log['setup'],flush=True)
                assert 'PLAY DEBUG' in log['setup']
                p=read(0xd0395ef4)
                assert p and read(p+0x1680)==0x314b5850
                image=EG.read_bytes()
                assert s.remote.memory(0x11e12000,256)==image[0x11e12000-0x10020000:0x11e12100-0x10020000]
                log['switches']=[]
                log['scope']='QEMU boot, menu callbacks on CPU 02, no simulated REC button. No sensor or frame model. Virtual device error is cleared before positive menu cases only.'
                def sample():
                    return dict(target=read(p+0x168c),reason=read(p+0x1690),serial=read(p+0x1694),phase=hex(read(p+0x1698)),error=hex(read(0xc24dfb0c)),request=hex(read(0xd0395ec0)),active=hex(read(0xd0395ec4)),tall=hex(read(0xd038eae0)),wide=hex(read(0xd038eae8)),sensor=read(0xc18fae0c,1),layout=read(0xc261ef00,1),prop=[read(0xc24e96fc+4*k) for k in range(3)],cmd=[read(0xd0395ed0+4*k) for k in range(3)],prep=read(0xc18c0609,1))
                log['before_menu']=sample()
                for j,i in enumerate([1,1,0,2,1]):
                    cb=read(read(read(0xc187bd58+16)+4*(13+i))+196)
                    assert cb&1 and 0x11e10000<cb<0x11e20000
                    if j and read(0xc24dfb0c):
                        rp.write(s,0xc24dfb0c,bytes(4))
                    item=dict(index=i,cb=hex(cb),before=sample())
                    log['switches'].append(item)
                    item['status']=call(cb,0,0,0,0)
                    item['immediate']=sample()
                    s.run_for(0.6)
                    item['after']=row=sample()
                    print('choice',i,row,flush=True)
                    if j==0 and item['before']['error']!='0x0':
                        assert row['request']=='0x0'
                    else:
                        assert row['target']==[3,2,5][i] and row['cmd']==[1,4 if i==1 else 5,0]
                        assert row['serial']==item['before']['serial']+1
                        assert row['wide']==('0x39303457' if i==2 else '0x0')
                        assert row['tall']==('0x0' if i==1 else '0x3532474f')
            if case=='bare':assert 'PLAY DEBUG' not in log['root']
            log['menu_passed']=True
        finally:
            (D/'report'/('qemu-'+case+'.json')).write_text(json.dumps(log,indent=2))
            s.close()
if __name__=='__main__':run(sys.argv[1])

