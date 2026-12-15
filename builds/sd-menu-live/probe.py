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
        video_source.video_source=partial(video_source.video_source,max_frames=4)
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
            s.run_for(4)
            shot('lv')
            print([hex(read(0x20144000+a)) for a in [0x210,0x220,0x240,0x250,0x260]])
            addr=0xc1820000
            buf=b''.join(s.remote.memory(a,1024) for a in range(addr,addr+0x10000,1024))
            a=np.frombuffer(buf,'<i4')
            for i in np.where((a[:-4]>0x10300000)&(a[:-4]<0x10800000)&(a[:-4]%2==1)&(abs(a[1:-3]-a[:-4]-570)<540)&(abs(a[2:-2]-a[:-4]-4184)<3300)&(abs(a[3:-1]-a[2:-2]-424)<520))[0]:
                print(hex(addr+i*4),*[hex(x) for x in a[i-3:i+6]])
            for j,key in enumerate(['i','ok','right','left','up']):
                print(z50_input.queue_mcu_key(env,key),flush=True)
                s.run_for(10)
                shot(str(j)+key)
        finally:
            s.close()
if __name__=='__main__':run()
