/* SPDX-License-Identifier: GPL-3.0-or-later
 * Z50 C2.60. SD picker for the LCD. Do not write the Y or UV planes.
 * Only NKAAPP may own selection state or allocate and release cube data. */
static uint8_t clip8(int v) { return v<0?0:v>255?255:(uint8_t)v; }
static int frame_addr(unsigned a,unsigned bytes) {
    return (a>=0x80000000 && a<0xe0000000 && bytes<=0xe0000000-a) ||
           (a>=0xef000000 && a<0xf0000000 && bytes<=0xf0000000-a);
}
typedef struct {
    unsigned h,bank,ys,us,nv12;
    volatile const uint8_t *y,*uv;
} source_t;
static int source3(source_t *v) {
    volatile uint32_t *lcd=API->disp_lcd;
    unsigned fmt=lcd[0x200/4]&~0x100u, wh=lcd[0x204/4];
    v->h=wh>>16;
    v->bank=(lcd[0x260/4]>>8)&3;
    v->ys=lcd[0x240/4]; v->us=lcd[0x250/4];
    unsigned ya=lcd[0x210/4+v->bank],ua=lcd[0x220/4+v->bank];
    v->nv12=fmt==0x300004;
    v->y=(void *)ya; v->uv=(void *)ua;
    /* Z50 C2.60 movie LCD, measured via the S153 overlay service.
     * Four rotating NV12 pairs. Do not admit arbitrary F1/F2 addresses,
     * cross-bank transitions or other geometry on this path. */
    int camera_pair=v->nv12 && v->ys==768 && v->us==768 &&
        (v->h==404 || v->h==480) &&
        (ya==0xf1c5ac00u || ya==0xf1e1ec00u ||
         ya==0xf1fe2c00u || ya==0xf21a6c00u) && ua==ya+0x12d400u;
    return (lcd[0x110/4]&1) && (v->nv12 || fmt==0x300000) &&
        (wh&65535)==720 && v->h>=240 && v->h<=480 && !(v->h&1) &&
        v->ys>=720 && v->us>=720 && v->ys<=4096 && v->us<=4096 &&
        (camera_pair || (frame_addr(ya,v->ys*v->h) && frame_addr(ua,v->us*(v->h>>v->nv12))));
}
static int sample3(uint8_t *buf,unsigned *height) {
    source_t v,w;
    if (!source3(&v)) return 0;
    *height=v.h/4;
    for (unsigned j=0;j<*height;j++) {
        volatile const uint8_t *y=v.y+(4*j)*v.ys;
        volatile const uint8_t *uv=v.uv+((4*j)>>v.nv12)*v.us;
        /* An unwritten DMA stripe contains zero chroma pairs. Even black
         * video has neutral chroma. Reject the sample before painting it. */
        unsigned chroma=0;
        for (unsigned i=0;i<720;i+=4) {
            unsigned cb=uv[i],cr=uv[i+1];
            *buf++=y[i]; *buf++=cb; *buf++=cr;
            chroma|=cb|cr;
        }
        if (!chroma) return 0;
    }
    barrier();
    return source3(&w) && w.bank==v.bank && w.y==v.y && w.uv==v.uv &&
        w.ys==v.ys && w.us==v.us && w.h==v.h && w.nv12==v.nv12;
}
static int same_osd(const z50_osd_t *os) {
    z50_osd_t now;
    return z50_osd(API,&now) && now.color==os->color && now.alpha==os->alpha &&
        now.color_stride==os->color_stride && now.alpha_stride==os->alpha_stride &&
        now.w==720 && now.h==480;
}
static void live_tone(uint8_t table[256],const state_t *trial) {
    const uint16_t *v=trial->bank[(trial->active-1)&1].curve[0];
    for (unsigned i=0,k=1;i<256;i++) {
        unsigned x=(29271*i+127)/255;
        while (k<204 && stock[k]<x) k++;
        unsigned span=stock[k]-stock[k-1], value=v[k-1];
        if (span) value+=((x-stock[k-1])*(v[k]-v[k-1])+span/2)/span;
        table[i]=(value*255+14635)/29271;
    }
}
static void paint_live(z50_osd_t *os,const uint8_t *buf,unsigned h,const cube_t *cube,const uint8_t *tone) {
    unsigned rows=h<104?h:104, start=(h-rows)/2;
    buf+=start*540;
    for (unsigned j=0;j<rows;j++) {
        uint32_t *row=(void *)(os->color+(240-rows*2+4*j)*os->color_stride);
        for (unsigned i=0;i<180;i++,buf+=3) {
            int y=298*(buf[0]-16)+128,u=buf[1]-128,v=buf[2]-128;
            uint16_t p[3]={257u*clip8((y+409*v)>>8),257u*clip8((y-100*u-208*v)>>8),
                           257u*clip8((y+516*u)>>8)};
            if (tone) for (unsigned c=0;c<3;c++) p[c]=257u*tone[p[c]/257];
            if (cube) lookup3(cube,p);
            uint32_t pair=z50_yuv_pair((p[0]+128)/257,(p[1]+128)/257,(p[2]+128)/257);
            row[2*i]=row[2*i+1]=pair;
        }
        for (unsigned k=1;k<4;k++) API->memcpy((uint8_t *)row+k*os->color_stride,row,1440);
    }
}
__attribute__((noinline)) unsigned sd_live_keys(void) {
    return z50_keys(API);
}
static int live_picker(menu_t *m) {
    unsigned order[MAX_ROWS],n=0,pos=0;
    state_t *s=reserve();
    if (!s) return -32;
    for (unsigned i=0;i<m->n;i++) {
        row_t *r=&m->row[i];
        if (r->op!=CUBE && r->op!=LOG) continue;
        if ((r->op==LOG && (s->active&4) && equal(s->filename[(s->active-1)&1],r->arg)) ||
            (r->op==CUBE && !(s->active&4) && equal(s->cube_name,r->arg))) pos=n;
        order[n++]=i;
    }
    if (!n) return -52;
    z50_osd_save_t save;
    z50_osd_t *os=&save.s;
    for (unsigned i=0;;i++) {
        if (z50_osd(API,os) && os->w==720 && os->h==480) break;
        if (i>=40 || *API->stop_request) return -40;
        API->tk_dly_tsk(10);
    }
    uint8_t *buf=API->malloc(180*120*3,0);
    if (!buf) return -20;
    unsigned h;
    source_t check;
    if (!source3(&check)) { API->free(buf); return -56; }
    int32_t ids[UI_TASK_COUNT];
    ui_suspend(ids);
    z50_osd_save(API,&save);
    int rc=-20;
    if (save.copy) {
        state_t trial; API->bzero(&trial,sizeof trial);
        uint8_t tone[256];
        unsigned assist=s->assist;
        unsigned held=~0u,load=1,bypass=0,miss=0,ready=0,bad_profile=0;
        unsigned bg=m->bg,fg=m->ink;
        for (unsigned j=0;j<480;j++) {
            uint32_t *dst=(void *)(os->color+j*os->color_stride);
            for (unsigned i=0;i<360;i++) dst[i]=bg;
            for (unsigned i=0;i<720;i++) os->alpha[j*os->alpha_stride+i]=255;
        }
        rc=0;
        /* WW: the picker paints the LUT over the Live View, so show it the stock
         * picture. Hold the ISP profile off while choosing, restore on cancel. */
        unsigned hold_slot=m->movie && s->direct_on ? s->hue_slot : 0, committed=0;
        if (hold_slot) { s->hue_slot=0; barrier(); s->epoch++; }
        for (unsigned idle=0;idle<1000 && !*API->stop_request;idle++) {
            if (!same_osd(os) || API->settings_get(MODE)!=m->movie) { rc=-40; break; }
            row_t *r=&m->row[order[pos]];
            if (load) {
                text_line(os,0,0," LOADING / SD",30,m->accent,bg);
                z50_osd_flush(API,os);
                char path[16]="A:\\";
                unsigned i=0;
                do { path[3+i]=r->arg[i]; } while (r->arg[i++]);
                if (trial.cube) { API->free(trial.cube); trial.cube=0; }
                if (r->op==LOG) {
                    ready=load_curve(&trial,r,path)==0 && (trial.active&4);
                    if (ready) live_tone(tone,&trial);
                } else ready=load3(&trial,r->arg,path)==0;
                load=0; bypass=0; bad_profile=0;
            }
            if (!sample3(buf,&h)) {
                if (++miss>=40) { rc=-56; break; }
                API->tk_dly_tsk(10);
                continue;
            }
            miss=0;
            if (!same_osd(os)) { rc=-40; break; }
            int log=r->op==LOG;
            paint_live(os,buf,h,ready && !bypass?trial.cube:0,
                       ready && !bypass && log && !assist?tone:0);
            text_line(os,0,0,"<",30,bg,m->accent);
            text_line(os,2,0,!ready?"READ ERROR / ORIGINAL":bypass?"ORIGINAL":r->label,25,bg,m->accent);
            text_char(os,29,0,'>',bg,m->accent);
            text_line(os,0,14,log?(assist?" DEVELOPED   DOWN LOG   OK SET":" FLAT   DOWN DEVELOP    OK SET"):bad_profile?(s->direct_on?" D4P ERROR / NOT APPLIED":" H32 ERROR / NOT APPLIED"):
                !trial.cube?" OK LUT OFF     MENU BACK":
                m->movie && s->hue_enabled?(s->direct_on?" UP A/B  OK ISP4    MENU BACK":" UP A/B  OK VIDEO   MENU BACK"):" PREVIEW ONLY  OK SET   MENU",30,fg,bg);
            z50_osd_flush(API,os);
            API->tk_dly_tsk(30);
            unsigned keys=sd_live_keys(),press=keys&~held;
            held=keys;
            if (!press) continue;
            idle=0;
            if (press&(Z50_MENU|Z50_I|Z50_SHUTTER_HALF|Z50_REC)) break;
            if ((press&Z50_OK) && ready) {
                if (log) {
                    char path[16]="A:\\";
                    unsigned i=0;
                    do { path[3+i]=r->arg[i]; } while (r->arg[i++]);
                    if (load_curve(s,r,path)) {ready=0;continue;}
                    load3(s,"OFF",0);
                    s->tone_id=s->view_id=r->owner;
                    s->assist=assist;
                    committed=1;
                    break;
                }
                if (!effects_choose(s,trial.cube,r->arg)) { bad_profile=1; continue; }
                s->active=0;
                cube_t *old=s->cube;
                barrier();
                s->cube=trial.cube;
                s->cube_id=r->owner;
                barrier();
                if (old) API->free(old);
                trial.cube=0;
                API->memcpy(s->cube_name,trial.cube_name,13);
                committed=1;
                break;
            }
            if (press&Z50_UP) bypass^=1;
            if (log && (press&Z50_DOWN)) {assist^=1;continue;}
            if (press&(Z50_LEFT|Z50_RIGHT|Z50_DOWN)) {
                pos=(pos+((press&Z50_LEFT)?n-1:1))%n;
                load=1;
            }
        }
        if (hold_slot && !committed) { s->hue_slot=hold_slot; barrier(); s->epoch++; }
        if (trial.cube) API->free(trial.cube);
        if (same_osd(os)) z50_osd_restore(API,&save);
        else API->free(save.copy);
    }
    ui_resume(ids);
    API->free(buf);
    return rc;
}
