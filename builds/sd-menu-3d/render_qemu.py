"""Run a standalone .cube on a short video via the EG renderer in full QEMU.
All SD reads, grading and RGB16 writes use the guest. Host supplies video I/O.
"""
import argparse
from fractions import Fraction
import json
import shutil
import struct
import tempfile
from pathlib import Path
from build import EG,sha
from qemu_test import fat,Session,z50_input,rp,fat_list
from frames import unpack_video,encode_video
from pack_cube import pack
from reference import stream,sample


def render(cube,folder,clip=None,count=8,rate=Fraction(8,1)):
    blob=pack(cube)
    meta=json.loads(EG.with_suffix('.json').read_text())
    assert sha(EG.read_bytes())==meta['sha256']
    folder.mkdir(parents=True,exist_ok=False)
    src=folder/'INPUT.R16'
    if clip:
        unpack_video(clip,src,count)
    else:
        src.write_bytes(stream(sample()))
    with src.open('rb') as f:
        _,w,h,n=struct.unpack('<4sIII',f.read(16))
    if max(w,h)>4096 or w*h*n>32000000 or (w|h)&1:
        raise ValueError('QEMU demo limit 32 megapixels total, even width and height required')
    cfg=b'Z50MENU 1\ntheme|ICE|3D LUT\npage|RENDER\ncube|USER.Z3D|CUSTOM\ngrade|RGB16|APPLY\nend\n'
    files={'USER.Z3D':blob,'Z50MENU.TXT':cfg,'INPUT.R16':src.read_bytes()}
    report=dict(sha256=meta['sha256'],cube=sha(blob),input=sha(files['INPUT.R16']),shape=[n,h,w,3],
                method='QEMU CPU02 guest commands on temporary FAT32. Host decode/encode, no REC.')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'temp.img'
        fat(path,files)
        local=Path(d)/EG.name
        shutil.copyfile(EG,local)
        s=Session('cube',firmware=local,sd_image=path,sd_writable=True,
                  output=Path(d)/'logs',device_env=z50_input.shooting_env())
        try:
            s.run_to(0x100531bc,seconds=50)
            s.run_for(12)
            def call(addr,args,timeout=90):
                return rp.call_on(s,'02',addr&~1,args,seconds=timeout)[0]
            for _ in range(30):
                if z50_input.selector_state(s)['setting_158e']==1: break
                s.run_for(2)
            if call(0x10172412,[0x158e,0,0,0])!=1: raise RuntimeError('guest movie mode unavailable')
            p=call(0x10172348,[16384,0])
            if not p or call(meta['symbols']['sd_read_menu'],[p])!=2: raise RuntimeError('guest SD menu unavailable')
            for i in range(2):
                rc=call(meta['symbols']['sd_apply'],[p+160+i*16],max(120,w*h*n//10000))
                report['load' if i==0 else 'render']=rc
                if rc: raise RuntimeError(f'guest action {i}: {rc:#x}')
            call(0x1017235a,[p])
        finally:
            s.close()
        data=fat_list.read_file(path,'/RESULT.R16')
    if len(data)!=len(files['INPUT.R16']) or data[:16]!=files['INPUT.R16'][:16]: raise RuntimeError('bad output')
    report['output']=sha(data)
    out=folder/'RESULT.R16'
    out.write_bytes(data)
    encode_video(out,folder/'result.mp4',rate)
    (folder/'report.json').write_text(json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cube',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('--clip',type=Path)
    p.add_argument('--frames',type=int,default=8)
    p.add_argument('--fps',type=Fraction,default=Fraction(8,1))
    args=p.parse_args()
    render(args.cube,args.folder,args.clip,args.frames,args.fps)
