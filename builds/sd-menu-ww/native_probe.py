"""QEMU boot on each selector. Probe native RAM descriptors via ARM calls in task context."""
from qemu_test import *
def run(mode):
    info=json.loads(EG.with_suffix('.json').read_text())
    sy=info['symbols']
    log=dict(selector=mode,sha256=sha(EG.read_bytes()),pages={},method='GDB calls to sd_mount, sd_read_menu and sd_apply with real guest heap, settings and FAT32.')
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
        files.update({p.name:p.read_bytes() for p in (HERE/'out/library').iterdir() if p.is_file()})
        files['INPUT.R16']=stream(sample())
        files['Z50A.CFG']=bytes.fromhex('5A465031010000000000000005000000BABA824E29298576E2E282799EC5FA9B')
        readback=json.loads((HERE.parent/'sd-menu-wq/report/card-readback.json').read_bytes())
        assert sha(files['Z50A.CFG'])==readback['preserved_cfg']
        assert len(files)==37
        for name,blob in files.items():
            if name=='Z50A.CFG': continue
            if name in ('MOD03.Z50','MOD04.Z50'):
                assert blob.count(b'bind|SETUP|PAGE\n')==1
                blob=blob.replace(b'bind|SETUP|PAGE\n',b'')
            assert sha(blob)==readback['verified'][name],name
        files.update({p.name:p.read_bytes() for p in (HERE/'out/hue').glob('*.H32')})
        files['HUE32.ON']=b'WS ISP'
        files.update({p.name:p.read_bytes() for p in (HERE/'out/direct').glob('*.D4P')})
        files['DIRECT4.ON']=b'WU'
        fat(d/'sd.img',files)
        local=d/EG.name
        shutil.copyfile(EG,local)
        s=Session('mod',firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env(selector=mode))
        def call(fn,*args):
            return rp.call_on(s,'02',fn&~1,list(args),seconds=100)[0]
        def read(a,n=4):
            return int.from_bytes(s.remote.memory(a,n),'little')
        def name(ptr):
            return s.remote.memory(ptr,30).split(b'\0')[0].decode()
        try:
            s.run_to(0x100531bc,seconds=160)
            s.run_for(18)
            for i in range(22):
                st=z50_input.selector_state(s)
                if st['setting_158e']==int(mode=='movie') and st['movie_switch']==(mode=='movie') and read(0xc201d9c8+0x42*12+4):break
                s.run_for(2)
            log['settings']=st
            print(st,flush=True)
            assert call(0x10172412,0x158e,0,0,0)==int(mode=='movie')
            # QEMU only. Reproduce the pre-initialization content read on Z50.
            # Reproduce all six words, before ANY menu parser call.
            cold=json.loads((HERE.parent/'sd-menu-wq/report/usb-wq-first.json').read_bytes())['state'][:6]
            observed=struct.pack('<6I',*cold)
            prior=s.remote.memory(0xd0395ee0,24)
            assert prior[16:]==bytes(8),prior.hex()
            s.remote.command('Md0395ee0,18:'+observed.hex())
            assert s.remote.memory(0xd0395ee0,24)==observed
            log.update(prior=prior.hex(),injected=observed.hex(),first_call='sd_mount',sd_files=len(files))
            n=call(0x10172348,24000,0)
            def scan():
                count=call(sy['sd_read_menu'],n)
                print('pages',count,flush=True)
                assert 1<=count<=11
                return [name(read(n+16+20*i)) for i in range(count)]
            idx=0 if mode=='movie' else 1
            def mount(i):
                ctx=[0xc187bcf8,0xc187eae8,0xc187d0d8,0xc187c040,0xc187bd58][i]
                orig=[28,34,41,40,16][i]
                add=call(sy['sd_mount'],i,ctx)
                assert add<=11,(i,hex(add))
                r,e,f=struct.unpack('<3I',s.remote.memory(ctx+12,12))
                assert (f&65535)==orig+add
                rows=[]
                for j in range(orig,orig+add):
                    slot=read(r+j*28)
                    event=read(e+j*4)
                    assert read(event+192)==0x270
                    label=name(read(0xc201d9c8+12*slot+4))
                    rows.append(dict(label=label,callback=hex(read(event+196))))
                print(i,rows,flush=True)
                return rows
            log['pages']['root']=mount(idx)
            assert read(0xd0395ef0)==0x314d4453
            assert s.remote.memory(0xd0395ee0,16)==observed[:16]
            assert len(log['pages']['root'])==9
            assert {'MY LUTS','MY TOOLS'} <= {r['label'] for r in log['pages']['root']}
            log['tabs']=scan()
            assert 'GAMES' in log['tabs']
            assert ('VIDEO PROFILES' in log['tabs'])==(mode=='movie')
            assert ('PHOTO TOOLS' in log['tabs'])==(mode=='photo')
            assert 'GAMES' in [r['label'] for r in log['pages']['root']]
            log['pages']['settings']=mount(2)
            if mode=='movie':
                log['pages']['pc']=mount(3)
                log['pages']['frame']=mount(4)
                assert len(log['pages']['frame'])==4
            assert ['SD ADD-ONS','APPS','GAMES','MY TOOLS','LIVE GUIDES']==[x['label'] for x in log['pages']['settings']]
            assert call(sy['sd_apply'],n+256)==0
            assert scan()==['SETTINGS']
            assert [r['label'] for r in mount(idx)]==['SD ADD-ONS']
            assert call(sy['sd_apply'],n+256)==0
            assert scan()==log['tabs']
            log['passed']=True
        finally:
            s.close()
            (HERE/'report'/('native-'+mode+'.json')).write_text(json.dumps(log,indent=2))
if __name__=='__main__':run(sys.argv[1])
