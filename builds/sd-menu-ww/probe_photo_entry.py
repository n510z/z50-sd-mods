"""Capture native WS traces in the photo selector. Do not inject any viewer calls."""
from qemu_test import *
from boot_health import calibration_nor
from PIL import Image
def run():
    out={'sha256':sha(EG.read_bytes()),'model':'QEMU selector photo, synthetic frame, EXMCU inputs'}
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        path=d/'sd.img'
        fat(path)
        local=d/EG.name
        shutil.copyfile(EG,local)
        env=z50_input.shooting_env(selector='photo')
        env.update(z50_input.live_view_env())
        env.update(calibration_nor()[0])
        z50_input.attach_virtual_lens(env,stock=False,attach_ms=25000)
        env['Z50_EXMCU_KEY_FILE']=str(d/'keys.bin')
        import video_source
        from functools import partial
        video_source.video_source=partial(video_source.video_source,max_frames=6)
        s=Session('lv',firmware=local,sd_image=path,sd_writable=True,output=d/'logs',device_env=env,
                  lcd_live_bridge=True,copy_fill_model=True,frame_video='synthetic')
        def read(a,n=4):return int.from_bytes(s.remote.memory(a,n),'little')
        def shot(step):
            scene=read(0xc182c574,1)
            obj=read(0xc202479c+scene*4)
            tile=read(0xc18326f8)
            v=dict(scene=scene,handler=hex(read(obj+20)) if obj else None,ui=hex(read(0xc182c324,2)),
                   context=read(0xc202a9d8,1),index=tile,mode=read(0xc24df5f4),ready=read(0xc18c0658),
                   table=s.remote.memory(0xc202ac4c,24).hex(),loader=s.remote.memory(0xd0395ee0,24).hex(),
                   lcd=[hex(read(0x20144000+a)) for a in [0x110,0x200,0x204,0x210,0x220,0x240,0x250,0x260]])
            out[step]=v
            print(step,v,flush=True)
            ppm=s.graphics/'gui-latest.ppm'
            if ppm.exists():Image.open(ppm).save(HERE/'report'/('photo-'+step+'.png'))
            (HERE/'report/photo-entry.json').write_text(json.dumps(out,indent=2))
        try:
            s.run_to(0x100531bc,seconds=120)
            for _ in range(36):
                s.run_for(4)
                if read(0xc18c0658)==3 and not read(0xc182c8dc):break
            s.run_for(7)
            shot('ready')
            for key in ['i','ok']:
                print(z50_input.queue_mcu_key(env,key),flush=True)
                s.run_for(12)
                shot(key)
        finally:s.close()
if __name__=='__main__':run()
