from qemu_test import *
from boot_health import calibration_nor
from PIL import Image
base=HERE/'report'
def run(checkpoint=False,idmac=False):
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        path=d/'card.img'
        fat(path)
        local=d/EG.name
        shutil.copyfile(EG,local)
        env=z50_input.shooting_env()
        env.update(z50_input.live_view_env())
        env.update(calibration_nor()[0])
        if idmac: env.update(Z50_IDMAC_ERROR_IRQ='1',Z50_IMP_STREAM='1',Z50_IIP_CH1_LATENCY='1',Z50_IIP_FE_SYNC='1')
        z50_input.attach_virtual_lens(env,stock=False,attach_ms=25000)
        env['Z50_EXMCU_KEY_FILE']=str(d/'keys.bin')
        import video_source
        from functools import partial
        video_source.video_source=partial(video_source.video_source,max_frames=3)
        try:
            s=Session('lv',firmware=local,sd_image=path,sd_writable=True,output=d/'logs',device_env=env,
                  lcd_live_bridge=True,copy_fill_model=True,frame_video='synthetic')
        except Exception:
            log=d/'logs/devices.log'
            if log.exists():print(log.read_text(errors='replace')[-1200:])
            raise
        def read(a,n=4): return int.from_bytes(s.remote.memory(a,n),'little')
        def shot(name):
            print(name,read(0xc18c0658),read(0xc182c8dc),z50_input.lcd(s),flush=True)
            ppm=s.graphics/'gui-latest.ppm'
            if ppm.exists(): Image.open(ppm).save(base/(name+('-irq' if idmac else '-cp' if checkpoint else '')+'.png'))
        try:
            print('boot',sha(local.read_bytes()),flush=True)
            if checkpoint: s.run_to(0x100531bc,seconds=120)
            for i in range(42):
                s.run_for(5)
                print(i,read(0xc18c05f9,1),read(0xc18db25c,1),hex(read(0x20144204)),read(0x20146110),read(0xc18c0658),read(0xc182c8dc),flush=True)
                if read(0xc18c0658)==3 and not read(0xc182c8dc):break
            s.run_for(13 if checkpoint else 5)
            assert read(0xc18c0658)==3 and not read(0xc182c8dc)
            shot('quick-lv')
            print([hex(read(0x20144000+a)) for a in [0x210,0x220,0x240,0x250,0x260]])
            def inspect(step):
                a=read(0xc182c574,1)
                obj=read(0xc202479c+a*4)
                print(step,a,hex(obj),hex(read(obj+20)),read(0xc18c0650),s.remote.memory(0xc182c324,32).hex(),s.remote.memory(0xd0395ee0,24).hex(),flush=True)
            inspect('ready')
            meta=json.loads(EG.with_suffix('.json').read_text())
            sy=meta['symbols']
            print('sha256',sha(local.read_bytes()))
            def stop(a,name):
                s.run_to(a & ~1,seconds=105)
                inspect(name)
                print('regs', {k:v for k,v in s.remote.registers().items() if k in ('r0','r2','r4','r6','r15')})
            def key(name):
                print(z50_input.queue_mcu_key(env,name))
            key('i')
            stop(0x10396536,'opened')
            s.run_for(3)
            shot('quick-tile')
            print('tile',read(0xc202a9d8,1),read(0xc18326f8),s.remote.memory(0xc202ac4c,24).hex())
            assert read(0xc182c324,2)==0x3500
            assert read(0xc202ac4c+2*read(0xc18326f8),2)==6
            key('ok')
            print('callback',hex(read(0x11117238)),hex(sy['sd_tile_ok']),flush=True)
            for attempt in range(3):
                try:
                    s.run_to(0x10396696,seconds=20)
                    print('key code',s.remote.registers()['r0'],flush=True)
                    if int(s.remote.registers()['r0'],16)==0x1b: break
                except RuntimeError:
                    inspect('timeout')
                    shot('timeout')
                    key('ok')
            stop(sy['sd_tile_ok'],'custom')
            stop(sy['sd_menu'],'menu')
            # The LCD bridge can leave the guest DMA planes blank.
            # Feed a deterministic calibration pattern only on a blank synthetic input.
            lcd=0x20144000
            bank=(read(lcd+0x260)>>8)&3
            ya=read(lcd+0x210+4*bank)
            ua=read(lcd+0x220+4*bank)
            if (read(lcd+0x204)==(404<<16|720) and read(lcd+0x200)==0x300004
                    and read(lcd+0x240)==read(lcd+0x250)==768 and
                    ya==0xef194000 and ua==0xef2c1400 and
                    not any(s.remote.memory(ya,720)+s.remote.memory(ua,720))):
                print('QEMU blank Y/UV. Feeding synthetic NV12 via debugger.')
                yy=np.tile(np.linspace(16,235,768,dtype=np.uint8),(404,1))
                c=np.empty((202,768),np.uint8)
                c[:,::2]=np.linspace(65,186,202,dtype=np.uint8)[:,None]
                c[:,1::2]=np.linspace(65,186,384,dtype=np.uint8)
                for loc,data in ((ya,yy.tobytes()),(ua,c.tobytes())):
                    for j in range(0,len(data),1800):rp.write(s,loc+j,data[j:j+1800])
            stop(sy['sd_live_keys'],'first')
            s.run_for(2)
            shot('quick-first')
            print('PASS through EXMCU to picker')
            # Hold long enough for the polling application to observe both edges.
            key('right')
            s.run_for(10)
            shot('next')
            key('ok')
            stop(0x11e179dc,'closed')
            p=read(0xd0395ef4)
            assert p and read(p+2676)
            print('active',s.remote.memory(p+2680,13))
            assert s.remote.memory(p+2680,11)==b'ARCTIC.Z3D\0'
            print('PASS EXMCU ARCTIC')
        finally:
            if idmac:
                for name in ('uart.log','devices.log'):
                    src=d/'logs'/name
                    if src.exists():shutil.copyfile(src,base/('irq-'+name))
            s.close()
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--checkpoint',action='store_true',help='Pause at the kernel checkpoint before polling readiness')
    p.add_argument('--idmac',action='store_true',help='Enable S184 IDMAC error interrupt model')
    run(**vars(p.parse_args()))
