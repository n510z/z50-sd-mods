import build_xb as xa
xa.WY=xa.HERE.parent/'sd-menu-wz'
xa.SLOT=0x11387ff0
import sys
sys.path.insert(0,str(xa.WY))
from qemu_test import *
from ptp_virtual_session import install_virtual_sender,capture_response,container,SEND_RESP
from build import SOURCE
def test(case):
 mode='photo' if case=='photo' else 'movie'
 files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()} if case!='blank' else {}
 if case=='ir2':
    import binascii
    prior=json.loads((xa.HERE.parent/'sd-menu-xa/report/card-backup-20261215-211707/before.json').read_text())
    sums={p['name']:p['sha256'].lower() for p in prior}
    for n,b in [('ZCLRA.CFG',5),('ZCLRB.CFG',6)]:
        a=(SOURCE.parent/'ZCLRA.CFG').read_bytes()
        cfg=a[:4]+struct.pack('<I',b)+a[8:-4]
        files[n]=cfg+struct.pack('<I',binascii.crc32(cfg))
        assert sha(files[n])==sums[n]
    files.update({p.name:p.read_bytes() for p in (xa.HERE.parent/'sd-menu-xa/ir2').iterdir()})

 log=dict(case=case,sha256=sha(xa.FW.read_bytes()),transport='QEMU / PTP container and original response breakpoint, no USB controller',pages={})
 with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    local=d/xa.FW.name
    shutil.copyfile(xa.FW,local)
    fat(d/'sd.img',files)
    s=Session('xb-'+case,firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env(selector=mode))
    def rd(a):return int.from_bytes(s.remote.memory(a,4),'little')
    try:
        s.run_to(0x100531bc,seconds=160)
        s.run_for(20)
        for i in range(28):
            if mode=='photo' or (rd(0xd0395ef0)==0x314d4453 and rd(rd(0xd0395ef4)+0x1360)==2):break
            s.run_for(2)
        fn=rd(xa.SLOT)&~1
        assert fn==(int(json.loads(xa.FW.with_suffix('.json').read_text())['usb'],16)&~1)
        log['class']={}
        for w,h,cls in [(3840,2560,0),(3840,2160,0),(3216,2160,0),(1920,1080,1),(1280,720,2),(3216,2560,1)]:
            val,_=rp.call_on(s,'02',0x104f232a,[w,h,0,0],seconds=25)
            log['class'][f'{w}x{h}']=val
            assert val==cls,(w,h,val)
        install_virtual_sender(s)
        for page in [0,1,2,3,4,5,6,7,8]:
            req=0xd0395200
            rp.write(s,req,container(0xfeed,[page,0x3141585a,0,0]))
            rc,events=rp.call_on(s,'02',fn,[0,req,0,0],observe=(SEND_RESP,),capture=capture_response,seconds=25)
            answer=next(x['params'] for x in events if x.get('pc')==hex(SEND_RESP))
            vals=[int(w,16) for w in answer]
            log['pages'][page]=vals
            print(case,page,answer,flush=True)
            assert rc==0
            if page==0:assert vals[:4]==[0x2001,0x3141585a,1,int(mode=='movie')]
            elif page==8:assert vals==[0x201d,0,0,0,0]
            elif case=='photo':assert vals==[0xa001,0,0,0,0]
            elif case=='ir2':
                if page==1:assert vals[1]==24
                if page==2:assert struct.pack('<3I',*vals[1:4]).rstrip(b'\0')==b'IRVIBES.Z3D'
                if page==5:assert vals[2]==int.from_bytes(files['IRVIBES.D4P'][-4:],'little')
            elif case=='blank' and page==1:assert vals[1]==0
        log['passed']=True
    finally:
        (xa.HERE/'report'/('qemu-'+case+'.json')).write_text(json.dumps(log,indent=2))
        s.close()
if __name__=='__main__':test(sys.argv[1])
