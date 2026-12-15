"""Boot the actual EG. Inject calls on CPU 02, never replace the kernel or file services."""
import json
import struct
import sys
import tempfile
from pathlib import Path
import shutil
from build import EG, ROOT, CARD, HERE, sha
sys.path.insert(0,str(ROOT/'emulator/emulator'))
import create_sd, fat_list
from reference import sample, stream, pixels, reference, encode
from build import LUT
import numpy as np
import z50_input
import record_probe as rp
from session_z50 import Session


def fat(path,files=None):
    info=create_sd.create(path,4096,cluster_kib=32)
    fat1=(create_sd.START+create_sd.RESERVED)*512
    size=info['fat_sectors']*512
    root=fat1+size*2
    if files is None:
        files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
        files['INPUT.R16']=stream(sample())
    with path.open('r+b') as f:
        cluster=3
        for i,(filename,data) in enumerate(sorted(files.items()),1):
            p=Path(filename)
            assert len(data)>0 and len(p.stem)<=8 and len(p.suffix)<=4
            name=p.stem.ljust(8)+p.suffix[1:].ljust(3)
            entry=struct.pack('<11sB14xHI',name.encode(),32,cluster,len(data))
            f.seek(root+32*i)
            f.write(entry)
            for j in range(0,len(data),32768):
                link=cluster+1 if j+32768<len(data) else 0xfffffff
                for off in (fat1,fat1+size):
                    f.seek(off+4*cluster)
                    f.write(struct.pack('<I',link))
                f.seek(root+32768*(cluster-2))
                f.write(data[j:j+32768])
                cluster+=1
        for n in [1,7]:
            f.seek((create_sd.START+n)*512+488)
            f.write(struct.pack('<II',info['clusters']-cluster+2,cluster))
    return info


def run(direct=False):
    filename='qemu-3d.json' if direct else 'qemu-buttons.json'
    meta=json.loads(EG.with_suffix('.json').read_text())
    assert sha(EG.read_bytes())==meta['sha256']
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'card.img'
        fat(path)
        local=Path(d)/EG.name
        shutil.copyfile(EG,local)
        s=Session('sdmenu',firmware=local,sd_image=path,sd_writable=True,
                  output=Path(d)/'logs',device_env=z50_input.shooting_env())
        report=dict(sha256=meta['sha256'],card=meta['card'],directory=str(s.out),
                    fixture='GDB guest calls, CPU 02, generated FAT32, no file or kernel stubs',
                    provenance=s.provenance)
        def call(key,at,args):
            v,_=rp.call_on(s,'02',at&~1,args,seconds=100)
            report[key]=v
            print(key,hex(v),flush=True)
            return v
        try:
            s.run_to(0x100531bc,seconds=40)
            s.run_for(14)
            report['slot']=s.remote.memory(0xc18e70ec,4).hex()
            p=call('heap',0x10172348,[16384,0])
            assert 0x80000000<=p<0xe0000000
            n=call('rows',meta['symbols']['sd_read_menu'],[p])
            assert n==21, n
            head=struct.unpack('<4I',s.remote.memory(p,16))
            report['title']=s.remote.memory(head[3],24).split(b'\0')[0].decode()
            assert head[:2]==(21,5)
            report['rows_read']=[]
            for i in range(n):
                label,arg,op,value=struct.unpack('<4I',s.remote.memory(p+160+16*i,16))
                report['rows_read'].append([s.remote.memory(label,26).split(b'\0')[0].decode(),op,value])
            print(report['rows_read'],flush=True)
            call('early_mode',0x10172412,[0x158e,0,0,0])
            for tick in range(14):
                addr63=struct.unpack('<I',s.remote.memory(0xc201d9c8+12*63+4,4))[0]
                if addr63 and s.remote.memory(addr63,7)==b'SD MENU': break
                s.run_for(2)
            report['label_wait_ticks']=tick
            for i in [0x3f,0x40]:
                ptr=struct.unpack('<I',s.remote.memory(0xc201d9c8+12*i+4,4))[0]
                report['text'+str(i)]=s.remote.memory(ptr,25).split(b'\0')[0].decode('ascii','replace') if ptr else ''
            report['selector']=z50_input.selector_state(s)
            report['display']=[s.remote.memory(0x20144000+k,4).hex() for k in (0x2110,0x2200,0x2204,0x2440,0x24c0)]
            print(report['selector'],report['display'],report['text63'],report['text64'],flush=True)
            for _ in range(10):
                if z50_input.selector_state(s)['setting_158e']==1: break
                s.run_for(1)
            if call('mode',0x10172412,[0x158e,0,0,0])==1:
                for i in [5,8,13]:
                    call('apply'+str(i),meta['symbols']['sd_apply'],[p+160+i*16])
                cell=s.remote.memory(0xd0395ef0,8)
                print('cell',cell.hex(),flush=True)
                if cell[:4]==b'SDM1':
                    addr=struct.unpack_from('<I',cell,4)[0]
                    report['state']=list(struct.unpack('<4I',s.remote.memory(addr,16)))
                    report['nkc_match']=s.remote.memory(addr+16,1252)==(CARD/'LOG10.NKC').read_bytes()

                if direct:
                    assert call('cube',meta['symbols']['sd_apply'],[p+160+16*16])==0
                    assert call('grade',meta['symbols']['sd_apply'],[p+160+20*16])==0
            call('free',0x1017235a,[p])
            call('picture_shortcut',meta['symbols']['sd_picture'],[])
            s.run_to(0x11e179dc,seconds=60)
            report['task_state']=list(struct.unpack('<4I',s.remote.memory(0xd0395ee0,16)))
            print('task', report['task_state'],flush=True)
            assert report.get('nkc_match') and report['state'][1:]==[120<<16|100,5,1]
            report['labels_ready']=report['text63']=='SD MENU' and report['text64']=='SD LUT / LOG'
            def read32(a): return struct.unpack('<I',s.remote.memory(a,4))[0]
            def write32(a,v): rp.write(s,a,struct.pack('<I',v))
            assert report['task_state'][2]==2**32-40
            if not direct:
                # Separate test: hardware OSD registers only, no host-drawn pixels.
                fb=call('framebuffer',0x10172348,[720*480*3+64,0])
                assert fb
                fb=(fb+31)&~31
                lcd=0x20144000
                regs={0x2200:0x30006,0x2204:480<<16|720,0x2440:fb,0x24c0:fb+720*480*2,
                      0x2500:1440,0x2540:720,0x2110:1}
                for off,v in regs.items(): write32(lcd+off,v)
                report['osd_fixture']={hex(k):hex(read32(lcd+k)) for k in regs}
                print(report['osd_fixture'],flush=True)
                call('picture_with_osd',meta['symbols']['sd_picture'],[])
                def capture(name):
                    st=list(struct.unpack('<4I',s.remote.memory(0xd0395ee0,16)))
                    report[name]={'task':st,'sample':s.remote.memory(fb+1440*96+96,64).hex(),
                                  'alpha':s.remote.memory(fb+720*480*2,8).hex()}
                    print(name,report[name],flush=True)
                # Synchronize pulses to actual guest polling, not wall time.
                anchor=bytes.fromhex('1420d3f8d8309847')
                rom=EG.read_bytes()
                offset=rom.index(anchor,meta['symbols']['sd_menu']-0x10020001)
                before=0x10020000+offset+8
                report['key_fixture']='decoded 0xc25565e8 at sd_menu polling PC '+hex(before)
                def press(key=None):
                    s.run_to(before,seconds=45)
                    if key:
                        index,mask=z50_input.KEYS[key]
                        loc=0xc25565e8+4*index
                        old=read32(loc)
                        write32(loc,old|mask)
                    s.run_to(before+4,seconds=100)
                    if key: write32(loc,old)
                press()
                capture('screen')
                press('down')
                press()
                capture('down')
                press('ok')
                press()
                capture('ok')
                for key in ('left','left','down','ok','down','down','down','ok'):
                    press(key)
                    press()
                capture('after_render')
                press('menu')
                s.run_to(0x11e179dc,seconds=45)
                capture('menu')
                report['state_after_keys']=list(struct.unpack('<4I',s.remote.memory(addr,16)))
                report['log12_match']=s.remote.memory(addr+16+1252,1252)==(CARD/'LOG12.NKC').read_bytes()
                print(report['state_after_keys'],report['log12_match'],flush=True)
                assert report['log12_match'] and report['state_after_keys'][2]==6
                assert report['menu']['task'][:3]==[0,0,0]
        finally:
            s.close()
            (HERE/'report'/filename).write_text(json.dumps(report,indent=2,default=str)+'\n')


        data=fat_list.read_file(path,'/RESULT.R16')
        result=pixels(data)
        ref=reference(LUT/('SUNSET.cube' if direct else 'ARCTIC.cube'),sample())
        errors=np.abs(ref.astype(int)-result)
        report.update(guest_rgb16=sha(data),shape=list(result.shape),max_error=int(errors.max()),
                      mean_error=float(errors.mean()),changed=int(np.any(result!=sample(),axis=-1).sum()))
        (HERE/'report'/('RESULT.R16' if direct else 'ARCTIC.R16')).write_bytes(data)
        report['host_encoded_mae_8bit']=float(encode(result,HERE/'report'/('sunset.mp4' if direct else 'arctic.mp4')))
        encode(sample(),HERE/'report/input.mp4')
        (HERE/'report'/filename).write_text(json.dumps(report,indent=2,default=str)+'\n')
        print('RGB16',report['shape'],report['max_error'],report['mean_error'],report['changed'])
        assert report['max_error']<=4 and report['changed']>70000


if __name__=='__main__':
    run('--direct' in sys.argv)
