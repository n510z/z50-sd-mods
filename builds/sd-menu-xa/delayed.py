import build_xa as xa
import sys
sys.path.insert(0,str(xa.WY))
from qemu_test import *
from ptp_virtual_session import install_virtual_sender,capture_response,container,SEND_RESP
from build import SOURCE
def test(case):
 mode='photo' if case=='photo' else 'movie'
 files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()} if case!='blank' else {}
 if case=='delayed':files['ZCLRA.CFG']=(SOURCE.parent/'ZCLRA.CFG').read_bytes()
 log=dict(case=case,sha256=sha(xa.FW.read_bytes()),transport='QEMU / PTP container and original response breakpoint, no USB controller',pages={})
 with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    local=d/xa.FW.name
    shutil.copyfile(xa.FW,local)
    fat(d/'sd.img',files)
    s=Session('xa-'+case,firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env(selector='photo',selector_edges=((12000,'movie'),)))
    def rd(a):return int.from_bytes(s.remote.memory(a,4),'little')
    try:
        s.run_to(0x100531bc,seconds=160)
        s.run_for(26)
        for i in range(28):
            if mode=='photo' or (rd(0xd0395ef0)==0x314d4453 and rd(rd(0xd0395ef4)+0x1360)==2):break
            s.run_for(2)
        print(z50_input.selector_state(s),flush=True)
        fn=rd(xa.SLOT)&~1
        assert fn==(int(json.loads(xa.FW.with_suffix('.json').read_text())['usb'],16)&~1)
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
            elif case=='delayed':
                if page==1:log["got_effect"]=vals[1]==24
                if page==2 and log["got_effect"]:assert struct.pack('<3I',*vals[1:4]).rstrip(b'\0')==b'IRVIBES.Z3D'
                if page==5 and log["got_effect"]:assert vals[2]==int.from_bytes(files['IRVIBES.D4P'][-4:],'little')
            elif case=='blank' and page==1:assert vals[1]==0
        log['passed']=True
    finally:
        (xa.HERE/'report'/('qemu-'+case+'.json')).write_text(json.dumps(log,indent=2))
        s.close()
if __name__=='__main__':test(sys.argv[1])
