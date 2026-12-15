"""Full QEMU with controlled LCD DMA and selector context. No host pixel grading."""
from qemu_test import *
from PIL import Image

def run(grid=False):
    meta=json.loads(EG.with_suffix('.json').read_text())
    sy=meta['symbols']
    assert sha(EG.read_bytes())==meta['sha256']
    report=dict(entry="grid" if grid else "selector",sha256=meta['sha256'],card=meta['card'],frames={},
                scope='QEMU EG, OS and FAT. GDB sets selector state, plane addresses, NV12 samples and decoded key pulses. Entry via actual native callback table.')
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        fat(d/'sd.img')
        local=d/EG.name
        shutil.copyfile(EG,local)
        s=Session('lv',firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env())
        def read(a,n=4):return int.from_bytes(s.remote.memory(a,n),'little')
        def write(a,v,n=4):rp.write(s,a,v.to_bytes(n,'little'))
        def block(a,data):
            for j in range(0,len(data),1800):rp.write(s,a+j,data[j:j+1800])
        def call(a,*args):return rp.call_on(s,'02',a&~1,list(args),seconds=100)[0]
        try:
            s.run_to(0x100531bc,seconds=200)
            s.run_for(15)
            for i in range(20):
                if z50_input.selector_state(s)['setting_158e']==1:break
                s.run_for(2)
            assert call(0x10172412,0x158e,0,0,0)==1
            fb=call(0x10172348,720*480*3+768*606+128,0)
            assert fb
            fb=(fb+31)&~31
            y=fb+720*480*3
            uv=y+768*404
            regs={0x2200:0x30006,0x2204:480<<16|720,0x2440:fb,0x24c0:fb+720*480*2,
                  0x2500:1440,0x2540:720,0x2110:1,0x110:1,0x200:0x300004,0x204:404<<16|720,
                  0x240:768,0x250:768,0x260:0,0x210:y,0x220:uv}
            for off,v in regs.items():write(0x20144000+off,v)
            print('framebuffer',hex(fb),flush=True)
            yy=np.tile(np.linspace(16,235,768,dtype=np.uint8),(404,1))
            c=np.empty((202,768),np.uint8)
            c[:,::2]=np.linspace(65,186,202,dtype=np.uint8)[:,None]
            c[:,1::2]=np.linspace(65,186,384,dtype=np.uint8)
            block(y,yy.tobytes())
            block(uv,c.tobytes())
            if grid:
                obj=0xc182c3e0
                write(0xc182c574,3,1)
                write(0xc182c324,0x3500,2)
                write(0xc202a9d8,2,1)
                write(0xc18326f8,0)
                block(0xc202ac4c,bytes.fromhex('06000100120019000d000a0005000f00080007000c000900'))
                cb=read(0x11117238)
                assert cb==sy['sd_tile_ok'] and read(obj+20)==0x10396697
            else:
                obj=0xc1831ba0
                write(0xc182c574,1,1)
                cb=read(obj+20)
                assert cb==sy['sd_pc_i']
            report['callback']=hex(cb)
            # The synthetic grid lacks the UI timer state of a real grid.
            # Call its installed event slot directly. Selector uses Nikon dispatch.
            report['method']='direct tile callback' if grid else 'native dispatcher'
            rc=call(cb) if grid else call(0x103738d4,obj,0x1f)
            print(report['method'],hex(cb),rc,flush=True)
            def press(tag,key=None):
                s.run_to(sy['sd_live_keys']&~1,seconds=240)
                ret=int(s.remote.registers()['r14'],16)&~1
                def line(j):return s.remote.memory(fb+j*1440,1440)
                head=line(4)
                mid=line(240)
                report['frames'][tag]=dict(pixels=sha(mid),title=sha(head),sample=mid[180:208].hex(),key=key)
                print(tag,report['frames'][tag],flush=True)
                if tag in ('sunset','arctic','original'):
                    data=b''.join(line(j) for j in range(480))
                    pix=np.frombuffer(data,np.uint8).reshape(480,360,4).astype(float)
                    l=pix[:,:,:2].reshape(480,720)-16
                    u,v=[pix[:,:,i].repeat(2,1)-128 for i in (2,3)]
                    rgb=np.stack([1.164*l+1.596*v,1.164*l-.392*u-.813*v,1.164*l+2.017*u],axis=-1)
                    Image.fromarray(rgb.clip(0,255).astype('uint8')).save(HERE/'report'/(('grid-' if grid else 'guest-')+tag+'.png'))
                if tag=='sunset':
                    yy[:,80:140]=235
                    block(y,yy.tobytes())
                if key:
                    index,mask=z50_input.KEYS[key]
                    at=0xc25565e8+4*index
                    old=read(at)
                    write(at,old|mask)
                s.run_to(ret,seconds=30)
                if key: write(at,old)
            press('sunset')
            press('motion','right')
            press('arctic')
            press('compare','up')
            press('original')
            press('save','ok')
            s.run_to(0x11e179dc,seconds=60)
            report['task']=list(struct.unpack('<III',s.remote.memory(0xd0395ee0,12)))
            assert report['task']==[0,0,0]
            fr=report['frames']
            assert len({fr[tag]['pixels'] for tag in ('sunset','motion','arctic','original')})==4
            assert fr['sunset']['title']==fr['motion']['title']!=fr['arctic']['title']
            p=read(0xd0395ef4)
            assert b'ARCTIC.Z3D\0' in s.remote.memory(p+2600,128)
            report['committed']='ARCTIC'
            report['passed']=True
            print('PASS',flush=True)
        finally:
            s.close()
            (HERE/'report'/('qemu-grid.json' if grid else 'qemu-live.json')).write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--grid',action='store_true',help='Call the installed Set Picture Control tile callback directly')
    run(parser.parse_args().grid)
