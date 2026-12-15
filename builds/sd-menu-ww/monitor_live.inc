/* SPDX-License-Identifier: GPL-3.0-or-later
 * Experimental WR LCD monitor. The firmware task runs from resident text.
 * Never launch this task from an unloadable NKA. Use a private immutable
 * copy of the candidate before it is published to the shared selection.
 * No writes to LCD Y/UV, DMA descriptors, encoder or capture buffers.
 * See test_monitor_live.py for the integration points and scope. */
#define MON_TAG 254u
#define MON_WIDTH 180u
#define MON_BLOCKS (MON_WIDTH*120u)
typedef struct {
    unsigned epoch, source, height;
    uint8_t sample[MON_BLOCKS*3];
    uint8_t mask[MON_BLOCKS];    /* one bit per pair of pixels in a 4x4 block */
    uint32_t last[MON_BLOCKS];
    uint32_t original[MON_BLOCKS*8];
    uint32_t snapshot[];         /* complete Z3D1, without the file CRC */
} monitor_frame_t;

static int monitor_osd(z50_osd_t *os) {
    /* Restrict writes to this single measured LCD surface. Never use a
     * previously returned pointer if another output has taken its place. */
    return z50_osd(API,os) && os->w==720 && os->h==480 &&
        os->color_stride==1440 && os->alpha_stride==720 &&
        (((unsigned)os->color==0xed127000u && (unsigned)os->alpha==0xed1cfc00u) ||
         ((unsigned)os->color==0xecca7000u && (unsigned)os->alpha==0xecd4fc00u));
}
static int monitor_scene(state_t *s) {
    /* The guide service and this full-frame display must not compete for
     * the same transparent pixels. While a guide is active it has priority. */
    return !loader_running() && !s->grid_id && !s->grid_busy &&
           *(volatile uint8_t *)0xc182c574u==0;
}
static int monitor_source(source_t *v) {
    if (!source3(v) || !v->nv12 || (v->h!=404 && v->h!=480) ||
            v->ys!=768 || v->us!=768) return 0;
    unsigned y=(unsigned)v->y;
    return (y==0xf1c5ac00u || y==0xf1e1ec00u ||
            y==0xf1fe2c00u || y==0xf21a6c00u) &&
            (unsigned)v->uv==y+0x12d400u;
}
static uint32_t monitor_color(const cube_t *cube,const uint8_t *src) {
    int y=298*(src[0]-16)+128,u=src[1]-128,v=src[2]-128;
    uint16_t p[3]={257u*clip8((y+409*v)>>8),257u*clip8((y-100*u-208*v)>>8),
                   257u*clip8((y+516*u)>>8)};
    lookup3(cube,p);
    return z50_yuv_pair((p[0]+128)/257,(p[1]+128)/257,(p[2]+128)/257);
}
static unsigned monitor_block(monitor_frame_t *f,z50_osd_t *os,unsigned i,unsigned y,
                              unsigned show) {
    unsigned mask=f->mask[i],owned=0,x=(i%MON_WIDTH)*4,changed=0;
    uint32_t color=show?monitor_color((const cube_t *)f->snapshot,f->sample+3*i):0;
    for (unsigned j=0;j<8;j++) {
        unsigned pos=(y+(j>>1))*720+x+(j&1)*2;
        volatile uint8_t *a=os->alpha+pos;
        volatile uint32_t *p=(void *)(os->color+pos*2);
        unsigned bit=1u<<j,slot=i*8+j;
        int ours=(mask&bit) && a[0]==MON_TAG && a[1]==MON_TAG && *p==f->last[i];
        if (show && (ours || (!a[0] && !a[1]))) {
            if (ours && f->last[i]==color) { owned|=bit; continue; }
            if (!ours) f->original[slot]=*p;
            *p=color;
            a[0]=a[1]=MON_TAG;
            owned|=bit;
            changed=1;
        } else if (!show && ours) {
            a[0]=a[1]=0;
            *p=f->original[slot];
            changed=1;
        }
    }
    f->last[i]=color;
    f->mask[i]=owned;
    return changed;
}
static int monitor_matches(state_t *s,monitor_frame_t *f) {
    return s->monitor_epoch==f->epoch && (unsigned)s->cube==f->source &&
           !s->hue_applied[0] && !s->hue_applied[1];
}
static int monitor_frame(state_t *s,monitor_frame_t *f,unsigned show) {
    z50_osd_t os;
    source_t src,after;
    if (!monitor_osd(&os)) return 0;
    unsigned h=0;
    if (show && monitor_matches(s,f) && monitor_scene(s) && monitor_source(&src) &&
        sample3(f->sample,&h) && monitor_source(&after) && src.y==after.y &&
        src.h==after.h && h*4==src.h && monitor_osd(&os) && monitor_scene(s)) {
        if (f->height && f->height!=h) show=0;
    } else show=0;
    if (show) f->height=h;
    if (!f->height) return 0;
    unsigned changed=0,rows=f->height;
    for (unsigned j=0;j<rows;j++) {
        if (!monitor_osd(&os)) return 0;
        if (show && (!monitor_matches(s,f) || !monitor_scene(s))) {
            /* Cancel the partially drawn frame, including preceding rows. */
            show=0;
            j=0;
        }
        for (unsigned i=0;i<MON_WIDTH;i++)
            changed|=monitor_block(f,&os,j*MON_WIDTH+i,240-2*rows+4*j,show);
    }
    if (changed && monitor_osd(&os)) z50_osd_flush(API,&os);
    if (!show) f->height=0;
    return show?4*rows:0;
}
static void monitor_task(int arg,void *data) {
    (void)arg; (void)data;
    state_t *s=state();
    if (s) {
        monitor_frame_t *f=s->monitor_data;
        if (f) {
            /* At startup the private candidate may not have been published
             * yet. Neither a cancelled selection nor a stale copy can draw. */
            for (unsigned j=0;j<30 && !monitor_matches(s,f) && s->monitor_epoch==f->epoch;j++)
                API->tk_dly_tsk(10);
            while (monitor_matches(s,f)) {
                /* 2 = painting or holding an overlay. Declare ownership before
                 * testing RUN1 so the menu cannot save our rendered pixels. */
                s->monitor_busy=2;
                barrier();
                monitor_frame(s,f,1);
                if (!f->height) { barrier(); s->monitor_busy=1; }
                API->tk_dly_tsk(60);
            }
            monitor_frame(s,f,0);
            s->monitor_data=0;
            API->free(f);
        }
        barrier();
        s->monitor_busy=0;
    }
    API->tk_exd_tsk();
}
/* Call after the first successful sd_read_menu() in sd_menu(), before the
 * picker or ANY save of the native OSD. The loader already owns RUN1 here.
 * A refusal leaves Nikon's own UI in control instead of saving stale pixels. */
static int monitor_prepare_menu(state_t *s) {
    if (!s) return 0;
    s->monitor_enabled=present("MONITOR.ON");
    if (!s->monitor_enabled) s->monitor_epoch++;
    barrier();
    if (!s->monitor_busy) return 1;
    if (!loader_running()) return 0;
    for (unsigned j=0;j<40 && s->monitor_busy==2;j++) API->tk_dly_tsk(10);
    barrier();
    return s->monitor_busy!=2;
}
/* Only the serial SD selection task calls this. next is still private.
 * A failed allocation/start affects the monitor only, never the LUT itself. */
static void monitor_choose(state_t *s,const cube_t *next) {
    unsigned epoch=++s->monitor_epoch;
    barrier();
    if (!next || !s->monitor_enabled || !valid_header(next)) return;
    for (unsigned j=0;j<30 && s->monitor_busy;j++) API->tk_dly_tsk(10);
    if (s->monitor_busy || epoch!=s->monitor_epoch) return;
    unsigned n=next->n,bytes=sizeof(cube_t)+n*n*n*12;
    monitor_frame_t *f=API->malloc(sizeof(*f)+bytes,0);
    if (!f) return;
    f->epoch=epoch;
    f->height=0;
    f->source=(unsigned)next;
    API->bzero(f->mask,sizeof f->mask);
    API->memcpy(f->snapshot,next,bytes);
    unsigned t[14];
    API->bzero(t,sizeof t);
    t[1]=0x41; t[2]=(unsigned)monitor_task; t[3]=0x27; t[4]=0x4000;
    t[12]=0x4d44335a; t[13]=0x004e4f;
    int id=API->tk_cre_tsk(t);
    if (id<=0) { API->free(f); return; }
    s->monitor_data=f;
    s->monitor_busy=1;
    barrier();
    if (API->tk_sta_tsk(id,0)<0) {
        ((int (*)(int))0x10036048u)(id);
        s->monitor_data=0;
        API->free(f);
        barrier();
        s->monitor_busy=0;
    }
}

