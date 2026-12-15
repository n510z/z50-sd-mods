/* Snapshot from the active live video layer. Never touch Y/UV or the recorder.
 * Downsample by two, hold the same pixels for the A/B toggle. */
static uint8_t clip8(int v) { return v<0?0:v>255?255:(uint8_t)v; }
static int grab3(uint16_t *dst,unsigned *height) {
    volatile uint32_t *lcd=API->disp_lcd;
    unsigned fmt=lcd[0x200/4], wh=lcd[0x204/4], w=wh&65535,h=wh>>16;
    unsigned nv12=fmt==0x300004 || fmt==0x300104;
    unsigned bank=(lcd[0x260/4]>>8)&3;
    unsigned ys=lcd[0x240/4],us=lcd[0x250/4];
    unsigned ya=lcd[0x210/4+bank],ua=lcd[0x220/4+bank];
    if (!(lcd[0x110/4]&1) || (!nv12 && fmt!=0x300000 && fmt!=0x300100) ||
        w!=720 || h<240 || h>480 || h%2 || ys<w || us<w || ys>4096 || us>4096 ||
        ya<0x80000000 || ua<0x80000000 || ya>=0xdfe00000 || ua>=0xdfe00000) return 0;
    *height=h*360/720;
    for (unsigned y=0;y<*height;y++) {
        const uint8_t *Y=(const uint8_t *)(ya+(y*2)*ys);
        const uint8_t *UV=(const uint8_t *)(ua+(nv12?y:y*2)*us);
        for (unsigned i=0;i<720;i+=2) {
            int a=298*((int)Y[i]-16)+128,u=UV[i]-128,v=UV[i+1]-128;
            *dst++=257u*clip8((a+409*v)>>8);
            *dst++=257u*clip8((a-100*u-208*v)>>8);
            *dst++=257u*clip8((a+516*u)>>8);
        }
    }
    return ((lcd[0x260/4]>>8)&3)==bank;
}
static int preview3(state_t *s) {
    if (!s->cube) return -52;
    z50_osd_save_t saved;
    z50_osd_t *os=&saved.s;
    if (!z50_osd(API,os) || os->w!=720 || os->h!=480) return -40;
    uint16_t *pixels=API->malloc(360*240*6,0);
    if (!pixels) return -20;
    unsigned height;
    if (!grab3(pixels,&height)) { API->free(pixels); return -56; }
    int32_t ids[UI_TASK_COUNT];
    ui_suspend(ids);
    z50_osd_save(API,&saved);
    int rc=-20;
    if (saved.copy) {
        unsigned on=1,dirty=1,held=~0u;
        rc=0;
        for (unsigned t=0;t<1200 && !*API->stop_request;t++) {
            if (dirty) {
                unsigned bg=z50_yuv_pair(17,23,30),fg=z50_yuv_pair(255,208,51);
                unsigned drawn=height<208?height:208,first=(height-drawn)/2;
                for (unsigned y=0;y<480;y++) {
                    uint32_t *row=(void *)(os->color+y*os->color_stride);
                    for (unsigned x=0;x<360;x++) {
                        row[x]=bg;
                        os->alpha[y*os->alpha_stride+x*2]=os->alpha[y*os->alpha_stride+x*2+1]=255;
                    }
                }
                for (unsigned y=0;y<drawn;y++) {
                    uint32_t *row=(void *)(os->color+(240-drawn+2*y)*os->color_stride);
                    uint32_t *next=(void *)((uint8_t *)row+os->color_stride);
                    for (unsigned x=0;x<360;x++) {
                        uint16_t *q=pixels+((y+first)*360+x)*3;
                        uint16_t p[]={q[0],q[1],q[2]};
                        if (on) lookup3(s->cube,p);
                        row[x]=next[x]=z50_yuv_pair((p[0]+128)/257,(p[1]+128)/257,(p[2]+128)/257);
                    }
                }
                text_line(os,1,0,on?"3D LUT":"ORIGINAL",10,fg,bg);
                text_line(os,14,0,s->cube_name,13,fg,bg);
                text_line(os,1,14,"OK COMPARE       MENU BACK",28,fg,bg);
                z50_osd_flush(API,os);
                dirty=0;
            }
            API->tk_dly_tsk(25);
            unsigned keys=z50_keys(API),pressed=keys&~held;
            held=keys;
            if (pressed&(Z50_MENU|Z50_REC|Z50_SHUTTER_HALF)) break;
            if (pressed&Z50_OK) { on^=1; dirty=1; }
        }
        z50_osd_restore(API,&saved);
    }
    ui_resume(ids);
    API->free(pixels);
    return rc;
}
