/* SPDX-License-Identifier: GPL-3.0-or-later
 * Shift the original icon strip one row to reveal the SD category.
 * Preserve the help footer and restore the native GUI on exit. */
#define SD_TABS 0x54414253u
__attribute__((used,noinline)) static int yellow(const uint8_t *p) {
    return p[0]>145 && p[2]<96 && p[3]>110;
}
__attribute__((used,noinline)) static int tabs_open(unsigned key) {
    /* Leaving the SD tab with UP/DOWN also leaves that key queued for the
     * suspended Nikon UI task. WU reopened SD on it (UP stuck at the top tab)
     * or let Nikon move one tab further (DOWN skipped PLAYBACK). The app left
     * a one-shot verdict: pass the key to Nikon (continue past the SD tab) or
     * swallow it (go back to the tab SD was opened from). */
    state_t *st=state();
    if (st && st->tab_key) {
        unsigned mark=st->tab_key, age=z50_ms()-st->tab_ms;
        st->tab_key=0;
        barrier();
        if ((mark&0xffffu)==key && age<1500) return (int)(mark>>16);
    }
    if (key!=0x249) {
        z50_osd_t os;
        if (!z50_osd(API,&os) || os.w!=720 || os.h!=480) return 0;
        unsigned y=key==0x247?4:388;
        if (!yellow(os.color+y*os.color_stride+8)) return 0;
    }
    if (loader_running()) return 0;
    menu_t *m=API->malloc(sizeof *m,0);
    if (!m) return 0;
    int active=sd_read_menu(m)>0 && (m->installed || m->invalid);
    API->free(m);
    if (!active) return 0;
    /* +1: opened with UP from the top tab, +2: with DOWN from the bottom tab. */
    REQUEST=key==0x249?SD_TABS:key==0x247?SD_TABS+1:SD_TABS+2;
    if (!((int (*)(void))0x11e179ed)()) return 1;
    REQUEST=0;
    return 0;
}
__attribute__((naked)) void sd_menu_event(void) {
    __asm__ volatile(
        "push.w {r4-r8,lr}\n mov r4,r0\n"
        "movw ip,#0xe095\n movt ip,#0x1041\n blx ip\n"
        "mov r7,r0\n movw r1,#0x247\n subs r1,r4,r1\n cmp r1,#2\n bhi 1f\n"
        "movw r1,#0x770c\n movt r1,#0xc183\n cmp r7,r1\n bne 1f\n"
        "ldr r2,[r7]\n movw r1,#2\n movt r1,#1\n cmp r2,r1\n bne 1f\n"
        "mov r0,r4\n bl tabs_open\n cbz r0,1f\n movs r0,#0\n pop.w {r4-r8,pc}\n"
        "1: mov r0,r7\n movw ip,#0x44a5\n movt ip,#0x1038\n bx ip\n");
}
static void panel(const z50_osd_t *o,unsigned x,unsigned y,unsigned w,unsigned h,unsigned color) {
    for (unsigned j=y;j<y+h;j++) {
        unsigned *dst=(void *)(o->color+j*o->color_stride+x*2);
        for (unsigned i=0;i<w/2;i++) dst[i]=color;
    }
}
static void tab_text(const z50_osd_t *o,unsigned x,unsigned y,const char *str,unsigned col) {
    /* 18 px advance, 3 px wide dots rounded to YUV422 pixel pairs. */
    for (; *str && x+18<=720; str++,x+=18) {
        const uint8_t *glyph=TEXT_FONT[text_glyph(*str)];
        for (unsigned j=0;j<7;j++) for (unsigned k=0;k<5;k++)
            if (glyph[j]&(16>>k)) panel(o,x+(3*k&~1u),y+j*4,k&1?4:2,4,col);
    }
}
static void tab_draw(const menu_t *m,const z50_osd_save_t *save,unsigned page,unsigned cursor,unsigned focus,const char *status) {
    const z50_osd_t *o=&save->s;
    const page_t *p=&m->page[page];
    const unsigned dim=z50_yuv_pair(166,166,166), black=z50_yuv_pair(12,12,12);
    unsigned fg=m->ink,bg=m->bg,hi=m->accent;
    /* Always start from the original buffer, never re-scroll a redraw.
     * Seven 60px icon slots, followed by the Nikon help slot. */
    for (unsigned y=0;y<480;y++) {
        unsigned *a=(void *)(o->alpha+o->alpha_stride*y);
        for (unsigned x=y<420?0:17;x<180;x++) a[x]=~0u;
        if (y>=360) continue;
        const uint8_t *src=save->copy+(y+60)*o->color_stride;
        unsigned *dst=(void *)(o->color+y*o->color_stride);
        if (yellow(src+8)) {
            for (unsigned x=0;x<32;x++) dst[x]=src[4*x]<105?dim:black;
        } else API->memcpy(dst,src,128);
    }
    panel(o,0,360,64,60,hi);
    tab_text(o,16,376,"SD",bg);
    panel(o,68,0,652,480,bg);
    tab_text(o,90,14,focus?"SD ADD-ONS":p->title,hi);
    panel(o,74,54,636,2,hi);
    unsigned pos=focus?page:cursor,total=focus?m->pages:p->count;
    unsigned top=pos<7?0:pos-6;
    const uint16_t gear[16]={0,384,6552,8184,4080,16380,32190,31134,31134,32190,16380,4080,8184,6552,384,0};
    for (unsigned i=0;i<7 && top+i<total;i++) {
        unsigned k=top+i, active=(focus!=2 && pos==k),y=62+50*i;
        unsigned ink=active?bg:fg;
        panel(o,74,y,636,46,active?hi:m->bar);
        if (focus) {
            unsigned id=m->page[k].id,any=0;
            const uint16_t *bits=id?m->icons[id]:gear;
            for (unsigned v=0;v<16;v++) {
                any|=bits[v];
                for (unsigned u=0;u<16;u++) if (bits[v]&(0x8000u>>u))
                    panel(o,90+2*u,y+7+2*v,2,2,ink);
            }
            if (!any) tab_text(o,98,y+9,"+",ink);
            tab_text(o,144,y+9,m->page[k].title,ink);
            tab_text(o,676,y+9,">",ink);
        } else {
            const row_t *r=m->row+p->first+k;
            tab_text(o,90,y+9,r->label,ink);
            if (r->op==GUIDE && r->value && m->previews) {
                const grid_t *g=m->previews+r->value-1;
                if (g->count) {
                    panel(o,582,y+3,76,40,black);
                    plot_guide(o,g,1,584,y+5,36,36,1);
                }
            }
            if (selected(r)) tab_text(o,672,y+9,"*",active?bg:hi);
        }
    }
    if (total>7) panel(o,712,62+top*347/total,6,347*7/total,hi);
    tab_text(o,88,438,focus==2?"OK OPEN     UP / DOWN NIKON":focus?"< NIKON    OK OPEN     MENU":status,dim);
    z50_osd_flush(API,o);
}
