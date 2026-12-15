"""Exercise the exact optional LCD DMA include on known blank and occupied memory."""
from pathlib import Path
import tempfile, subprocess, os
from build import HERE

test=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#define MAX(a,b) ((a)>(b)?(a):(b))
#define MIN(a,b) ((a)<(b)?(a):(b))
#define g_strcmp0 strcmp
static uint16_t lduw_le_p(const uint8_t *p){return p[0]|(p[1]<<8);}
static unsigned writes;
static void cpu_physical_memory_write(uint32_t a, uint8_t *p, size_t n){
    assert(n==768*404 || n==768*202);
    ++writes;
}
static unsigned lw=720,lh=404,ys=768,us=768,ya,ua;
static bool live=true,nv12=true;
static uint8_t yp[768*404],up[768*202];
static uint16_t frames[16+4+4];
static struct {
    bool lcd_live_bridge;
    uint16_t *frame_video;
    unsigned frame_video_frames,frame_video_w,frame_video_h,frame_video_stride,lcd_frames;
} board={true,frames,2,2,2,4,0},*s=&board;
static void present(void){
#include "preview_dma.inc"
}
int main(void){
    frames[16]=4095;
    frames[23]=4095;
    for(unsigned k=0;k<4;k++){
        ya=0xef194000+k*0x1c4000;
        ua=ya+0x12d400;
        memset(yp,0,sizeof yp);
        memset(up,0,sizeof up);
        board.lcd_frames=0;
        writes=0;
        yp[111]=1;
        present();
        assert(writes==0);
        yp[111]=0;
        nv12=false;present();nv12=true;
        ua+=4;present();ua-=4;
        ys=720;present();ys=768;
        assert(writes==0);
        present();
        assert(writes==2 && yp[0]==82 && up[0]==90 && up[1]==240);
        for(unsigned j=0;j<404;j++){
            assert(yp[768*j+719]==82);
            for(unsigned x=720;x<768;x++) assert(!yp[768*j+x]);
        }
        board.lcd_frames=1;
        present();
        assert(writes==4 && yp[0]==41 && up[0]==240 && up[1]==110);
        up[202*768-2]=33;
        present();
        assert(writes==4 && up[202*768-2]==33);
    }
    /* Supply a two-dimensional RGB ramp to the very same display model. */
    static uint16_t ramp[16+720*404];
    for(unsigned y=0;y<404;y+=2) for(unsigned x=0;x<720;x+=2) {
        uint16_t *p=ramp+16+y*720+x;
        p[0]=x*4095/718;
        p[1]=p[720]=y*4095/402;
        p[721]=(718-x)*4095/718;
    }
    up[202*768-2]=0;
    board.frame_video=ramp;
    board.frame_video_w=720;board.frame_video_h=404;
    board.frame_video_stride=1440;board.lcd_frames=0;
    present();
    assert(writes==6);
    FILE *out=fopen("scene.nv12","wb");
    assert(out && fwrite(yp,1,sizeof yp,out)==sizeof yp);
    assert(fwrite(up,1,sizeof up,out)==sizeof up);
    fclose(out);
    puts("PASS LCD 4 banks, motion, padding, occupied planes, format and address guards");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/'preview_dma.inc').write_text((HERE/'preview_dma.inc').read_text(encoding='utf-8-sig'))
    (p/'probe.c').write_text(test)
    env=dict(os.environ,Z50_REC_LCD_DMA='1')
    env['PATH']=r'C:\msys64\mingw64\bin;'+env['PATH']
    subprocess.run(['C:/msys64/mingw64/bin/gcc.exe','-O2','probe.c','-o','probe.exe'],env=env,cwd=d,check=True)
    subprocess.run([p/'probe.exe'],env=env,cwd=d,check=True)

    # Separate, controlled ARM test. This does not stand in for EXMCU evidence.
    from test_live import setup,enter,Y,UV
    from PIL import Image
    import numpy as np
    m,yy,c=setup()
    data=(p/'scene.nv12').read_bytes()
    m.u.mem_write(Y,data[:yy.size])
    m.u.mem_write(UV,data[yy.size:])
    assert enter(m,'@dma-sunset','right','@dma-arctic','up','@dma-original','ok')==0
    images=[]
    for name,label in [('sunset','SUNSET'),('arctic','ARCTIC'),('original','ORIGINAL')]:
        assert label in m.shots['@dma-'+name][0]
        im=np.asarray(Image.open(HERE/'report'/('dma-'+name+'.png')))[40:440].astype(int)
        assert im.std(axis=(0,1)).min()>25
        images.append(im)
    assert all(abs(images[i]-images[i-1]).mean()>2 for i in range(3))
    assert m.u.mem_read(Y,yy.size)==data[:yy.size] and m.u.mem_read(UV,c.size)==data[yy.size:]
    print('PASS model NV12 -> Unicorn ARM picker, SUNSET / ARCTIC / original')
