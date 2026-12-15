/* SPDX-License-Identifier: GPL-3.0-or-later
 * Local QEMU model for empty, known C2.60 720x404 display DMA banks.
 * The LCD bridge used to composite only into the host window. Publish
 * its Bayer source in the guest before the firmware reads the live layer.
 * Respect the 768-byte pitch and never replace real guest-produced frames. */
if (live && nv12 && s->lcd_live_bridge && s->frame_video && s->frame_video_frames &&
    lw == 720 && lh == 404 && ys == 768 && us == ys &&
    ya >= 0xef194000u && ya <= 0xef6e0000u && ua == ya + 0x12d400u &&
    (ya-0xef194000u)%0x1c4000u == 0 &&
    g_strcmp0(getenv("Z50_REC_LCD_DMA"), "1") == 0) {
    enum { YBYTES = 768*404, UVBYTES = YBYTES/2 };
    static uint8_t last[4][YBYTES+UVBYTES];
    static bool seen[4];
    unsigned slot=(ya-0xef194000u)/0x1c4000u;
    unsigned width=s->frame_video_w, height=s->frame_video_h, pitch=s->frame_video_stride;
    uint8_t *prev=last[slot];
    if (width>=2 && height>=2 && width<=8192 && height<=8192 && pitch>=width*2 &&
        !memcmp(yp,prev,YBYTES) && !memcmp(up,prev+YBYTES,UVBYTES)) {
        unsigned id=s->lcd_frames%s->frame_video_frames;
        const uint8_t *raw=(const uint8_t *)s->frame_video+32+(size_t)id*pitch*height;
        unsigned rows=MIN(height,(width*404u/720)&~1u);
        rows=MAX(rows,2u);
        for (unsigned j=0;j<404;j+=2) {
            unsigned sj=MIN((height-rows)/2+j*rows/404,height-2)&~1u;
            const uint8_t *row=raw+(size_t)sj*pitch;
            for (unsigned i=0;i<720;i+=2) {
                unsigned si=MIN(i*width/720,width-2)&~1u;
                const uint8_t *p=row+si*2;
                int red=(lduw_le_p(p)&4095)>>4;
                int green=((lduw_le_p(p+2)&4095)+(lduw_le_p(p+pitch)&4095))>>5;
                int blue=(lduw_le_p(p+pitch+2)&4095)>>4;
                int lum=16+((66*red+129*green+25*blue+128)>>8);
                unsigned off=j*768+i, uv=j/2*768+i;
                yp[off]=yp[off+1]=yp[off+768]=yp[off+769]=lum;
                up[uv]=128+((-38*red-74*green+112*blue+128)>>8);
                up[uv+1]=128+((112*red-94*green-18*blue+128)>>8);
            }
        }
        memcpy(prev,yp,YBYTES);
        memcpy(prev+YBYTES,up,UVBYTES);
        cpu_physical_memory_write(ya,yp,YBYTES);
        cpu_physical_memory_write(ua,up,UVBYTES);
        if (!seen[slot]) {
            fprintf(stderr,"Z50_REC_LCD_DMA slot=%u y=%08x uv=%08x input=%u\n",slot,ya,ua,id);
            seen[slot]=true;
        }
    }
}
