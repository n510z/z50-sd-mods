/* SPDX-License-Identifier: GPL-3.0-or-later
 * Limited range BT.709 as signalled by S185 x264. No padding writes. */
#include "cube3d.h"
static inline int rec_clip(int x, int lo, int hi) {
    return x<lo?lo:x>hi?hi:x;
}
static void rec_nv12(const cube_t *cube, uint8_t *y, uint8_t *uv,
                     unsigned w, unsigned h, unsigned sy, unsigned sc)
{
    for (unsigned j=0; j<h; j+=2, y+=sy*2, uv+=sc) {
        for (unsigned i=0; i<w; i+=2) {
            int cb=uv[i]-128, cr=uv[i+1]-128;
            int sum_u=0,sum_v=0;
            for (unsigned k=0;k<4;k++) {
                uint8_t *l=y+i+(k&1)+(k>>1)*sy;
                int v=298*(*l-16)+128;
                uint16_t p[3]={
                    rec_clip((v+459*cr)>>8,0,255)*257,
                    rec_clip((v-55*cb-136*cr)>>8,0,255)*257,
                    rec_clip((v+541*cb)>>8,0,255)*257
                };
                lookup3(cube,p);
                int r=(p[0]+128)/257,g=(p[1]+128)/257,b=(p[2]+128)/257;
                *l=rec_clip(16+((11966*r+40254*g+4064*b+32768)>>16),16,235);
                sum_u+=-6596*r-22188*g+28784*b;
                sum_v+=28784*r-26145*g-2639*b;
            }
            uv[i]=rec_clip(128+((sum_u+131072)>>18),16,240);
            uv[i+1]=rec_clip(128+((sum_v+131072)>>18),16,240);
        }
    }
}

