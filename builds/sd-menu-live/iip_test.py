"""Isolated S189 IIP + x264 model with an optional software 3D stage.
Only the temporary harness is recompiled. This is NOT measured EXPEED hardware.
"""
import binascii
import os
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import av
import numpy as np
from PIL import Image
from build import HERE, ROOT, CARD, sha
sys.path.insert(0,str(ROOT/'emulator/emulator'))
from host_gcc import gcc_command
from test_s189_x264 import HARNESS,MODELS
from reference import sample, reference
from video_source import _rgb_to_rggb12
from build import LUT

REPORT=HERE/'report'
STAGE=r'''
#include "cube3d.h"
static const cube_t *model_cube;
static void setup_model(void) {
    const char *path=getenv("SD_CUBE_MODEL");
    if (!path) return;
    char *buf=NULL;
    gsize len=0;
    assert(g_file_get_contents(path,&buf,&len,NULL) && len>=36);
    model_cube=(cube_t *)buf;
    assert(valid_header(model_cube));
    unsigned n=model_cube->n;
    assert(len==36+12*n*n*n);
}
'''
CONVERT=r'''
            unsigned r12=z50_iip_sample(a,b,x,0,v.frac[0]);
            unsigned g12=(z50_iip_sample(a,b,x,1,v.frac[0])+z50_iip_sample(c,d,x,0,v.frac[1])+1)>>1;
            unsigned b12=z50_iip_sample(c,d,x,1,v.frac[1]);
            int red,green,blue;
            if (model_cube) {
                uint16_t pixel[]={wide[r12],wide[g12],wide[b12]};
                lookup3(model_cube,pixel);
                red=(pixel[0]+128)/257;
                green=(pixel[1]+128)/257;
                blue=(pixel[2]+128)/257;
            } else {
                red=tone[r12]; green=tone[g12]; blue=tone[b12];
            }
'''
def build(tmp,env):
    original=(MODELS/'nikon-z50-iip-video.h').read_text()
    start=original.index('            int red = tone[')
    stop=original.index('            y[j*p->width+i]',start)
    modified=original[:start]+CONVERT+original[stop:]
    # Retain the input's linear/non-linear flag. Do not quantize via 8-bit tone[].
    needle='    const uint8_t *tone = s->iip_video->tone;'
    assert modified.count(needle)==1
    modified=modified.replace(needle,needle+'''
    uint16_t wide[4096];
    if (model_cube) for (unsigned i=0;i<4096;i++) {
        double x=i/4095.0;
        if (ldl_le_p(s->frame_video+28)&1)
            x=x<=0.0031308?12.92*x:1.055*pow(x,1.0/2.4)-0.055;
        wide[i]=(uint16_t)(x*65535+0.5);
    }''')
    (tmp/'nikon-z50-iip-video.h').write_text(modified)
    code=HARNESS.replace('#include "nikon-z50-iip-video.h"',STAGE+'\n#include "nikon-z50-iip-video.h"')
    code=code.replace('    z50_h264_init(&s);','    setup_model(); z50_h264_init(&s);')
    # Feed three DIFFERENT RGGB frames from a single source file.
    code=code.replace('32 + 1400*932*2;', '32 + n*1400*932*2;').replace('s.frame_video_frames = 1;', 's.frame_video_frames = n;')
    (tmp/'encoder.c').write_text(code)
    prefix=Path('C:/msys64/mingw64')
    flags=['-I'+str(prefix/'include/glib-2.0'),'-I'+str(prefix/'lib/glib-2.0/include'),
           '-L'+str(prefix/'lib'),'-lglib-2.0',str(prefix/'lib/libx264.a'),'-lwinpthread']
    subprocess.run([*gcc_command(),'-std=gnu11','-O2','-DZ50_HAVE_X264','-I',str(MODELS),
                    '-I',str(HERE),'encoder.c',*flags,'-lm','-o','iip.exe'],cwd=tmp,env=env,check=True)
    return {'iip_source':sha(original.encode()),'iip_model':sha(modified.encode()),'harness':sha(code.encode())}


def run():
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        env=dict(os.environ,PATH='C:/msys64/mingw64/bin;'+os.environ['PATH'],
                 Z50_H264_MODEL='1',Z50_H264_STREAM='1',Z50_H264_ENCODE='1',
                 Z50_H264_X264='1',Z50_H264_FLOW='0',Z50_H264_ALL_INTRA='0',
                 Z50_UHD25='1',Z50_H264_FPS='10',Z50_PYRAMID_NOISE='0',
                 Z50_IIP_VIDEO_DMA='1',Z50_IIP_GRID='0')
        env.pop('SD_CUBE_MODEL',None)
        report=build(tmp,env)
        report.update(scope='Standalone S189 harness, synthetic RGGB12 -> RGB16 -> optional tetrahedral LUT -> NV12 -> x264. No RTOS or real-time claim.')
        frames=sample(700,466,3)
        data=struct.pack('<4s7I',b'Z50V',1400,932,2800,3,25,1,1)
        for p in frames:
            b=((p.astype(int)+128)//257).astype(np.uint8).repeat(2,0).repeat(2,1)
            data+=_rgb_to_rggb12(b.tobytes(),1400,932)
        (tmp/'input.z50vid').write_bytes(data)
        cube=(CARD/'SUNSET.Z3D').read_bytes()
        assert binascii.crc32(cube[:-4])==int.from_bytes(cube[-4:],'little')
        (tmp/'lut.z3d').write_bytes(cube)
        report['cube']=sha(cube)
        decoded=[]
        for mode in ['stock','sunset']:
            if mode=='sunset': env['SD_CUBE_MODEL']='lut.z3d'
            r=subprocess.run([str(tmp/'iip.exe'),'3840','2160','3','input.z50vid'],cwd=tmp,env=env,
                             stderr=subprocess.PIPE,timeout=120)
            (REPORT/f'iip-{mode}.log').write_bytes(r.stderr)
            if r.returncode: raise ValueError(r.stderr.decode(errors='replace')[-1200:])
            path=REPORT/f'iip-{mode}.h264'
            path.write_bytes((tmp/'movie.h264').read_bytes())
            with av.open(str(path)) as video:
                pics=[frame.to_ndarray(format='rgb24') for frame in video.decode(video=0)]
            assert len(pics)==3 and all(p.shape==(2160,3840,3) for p in pics)
            assert len({sha(p.tobytes()) for p in pics})==3
            Image.fromarray(pics[0]).resize((720,405)).save(REPORT/f'iip-{mode}.png')
            decoded.append(np.stack([p[::24,::24,:] for p in pics]))
            report[mode]=dict(frames=len(pics),size=[3840,2160],sha256=sha(path.read_bytes()))
        source,graded=decoded
        expect=reference(LUT/'SUNSET.cube',source.astype('<u2')*257)/257
        report['mae_graded_to_target']=float(abs(graded-expect).mean())
        report['mae_bypass_to_target']=float(abs(source-expect).mean())
        print(report)
        assert report['mae_graded_to_target']<report['mae_bypass_to_target']*.6
        (REPORT/'iip.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__': run()
