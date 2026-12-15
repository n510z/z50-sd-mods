from qemu_test import *
from boot_health import calibration_nor
from PIL import Image
base=HERE/'report'
def run():
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        path=d/'card.img'
        fat(path)
        local=d/EG.name
        shutil.copyfile(EG,local)
        env=z50_input.shooting_env()
        env.update(z50_input.live_view_env())
        env.update(calibration_nor()[0])
        z50_input.attach_virtual_lens(env,stock=False,attach_ms=25000)
        env['Z50_EXMCU_KEY_FILE']=str(d/'keys.bin')
        import video_source
        from functools import partial
        video_source.video_source=partial(video_source.video_source,max_frames=6)
        s=Session('lv',firmware=local,sd_image=path,sd_writable=True,output=d/'logs',device_env=env,
                  lcd_live_bridge=True,copy_fill_model=True,frame_video='synthetic')
        def read(a,n=4): return int.from_bytes(s.remote.memory(a,n),'little')
        def shot(name):
            print(name,read(0xc18c0658),read(0xc182c8dc),z50_input.lcd(s),flush=True)
            ppm=s.graphics/'gui-latest.ppm'
            if ppm.exists(): Image.open(ppm).save(base/(name+'.png'))
        try:
            s.run_to(0x100531bc,seconds=45)
            for i in range(55):
                s.run_for(5)
                print(i,read(0xc18c05f9,1),read(0xc18db25c,1),hex(read(0x20144204)),read(0x20146110),read(0xc18c0658),read(0xc182c8dc),flush=True)
                if read(0xc18c0658)==3 and not read(0xc182c8dc):break
            s.run_for(8)
            shot('native-lv')
            print([hex(read(0x20144000+a)) for a in [0x210,0x220,0x240,0x250,0x260]])
            def inspect(step):
                a=read(0xc182c574,1)
                obj=read(0xc202479c+a*4)
                print(step,a,hex(obj),hex(read(obj+20)),read(0xc18c0650),s.remote.memory(0xc182c324,32).hex(),s.remote.memory(0xd0395ee0,24).hex(),flush=True)
            inspect('ready')
            print(z50_input.queue_mcu_key(env,'i'))
            s.run_to(0x103738e0,seconds=60)
            print('dispatch',s.remote.registers())
            s.run_for(28)
            inspect('i')
            shot('native-i')
            print(z50_input.queue_mcu_key(env,'ok'))
            s.run_to(0x103738e0,seconds=60)
            print('dispatch',s.remote.registers())
            inspect('pre-ok')
            print('tile',read(0xc202a9d8,1),read(0xc18326f8),s.remote.memory(0xc202ac4c,24).hex())
            print('source',s.remote.memory(read(0x20144210),64).hex(),s.remote.memory(read(0x20144220),64).hex())
            s.run_to(0x10396722,seconds=45)
            print('handler',s.remote.registers())
            s.run_for(15)
            inspect('ok')
            shot('native-ok')
            meta=json.loads(EG.with_suffix('.json').read_text())
            print('live',rp.call_on(s,'02',meta['symbols']['sd_live']&~1,[],seconds=80)[0])
            for k in range(9):
                s.run_for(4)
                inspect(k)
                shot('live'+str(k))
                if not read(0xd0395ee0):break
                if k==4: print(z50_input.queue_mcu_key(env,'right'))
                if k==7: print(z50_input.queue_mcu_key(env,'menu'))
        finally:
            s.close()
if __name__=='__main__':run()
