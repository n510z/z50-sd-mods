
static int selected(const row_t *r) {
    state_t *s=state();
    unsigned a=s?s->active:0;
    if (r->op==CUBE) return s && s->cube?equal(s->cube_name,r->arg):equal(r->arg,"OFF");
    if (r->op==RATE) return (s?s->rate:0)==r->value;
    if (r->op==VIEW) return (s?s->assist:0)==r->value;
    if (r->op==LUT || r->op==LOG) {
        if (!a) return equal(r->arg,"OFF");
        return (r->op==LOG)==!!(a&4) && equal(r->arg,s->filename[(a-1)&1]);
    }
    return 0;
}
static void draw(const menu_t *m,const z50_osd_t *s,unsigned page,unsigned cursor,const char *status) {
    unsigned ink=z50_yuv_pair(240,244,249), bg=z50_yuv_pair(18,24,34);
    unsigned dim=z50_yuv_pair(175,192,211), bar=z50_yuv_pair(36,48,66);
    const page_t *p=&m->page[page];
    for (unsigned y=0;y<480;y++) {
        uint32_t *alpha=(void *)(s->alpha+s->alpha_stride*y);
        for (unsigned x=0;x<180;x++) alpha[x]=0xffffffff;
    }
    text_line(s,0,0,"",30,ink,bar);
    text_line(s,1,0,m->title,25,ink,bar);
    text_line(s,0,1,"<",30,m->accent,bg);
    text_line(s,2,1,p->title,25,m->accent,bg);
    text_char(s,29,1,'>',m->accent,bg);
    text_line(s,0,2,"",30,ink,bg);
    for (unsigned j=0;j<10;j++) {
        unsigned i=(cursor/10)*10+j;
        const row_t *r=i<p->count?&m->row[p->first+i]:0;
        unsigned fg=i==cursor?bg:ink, paper=i==cursor?m->accent:bg;
        text_line(s,0,j+3,"",30,fg,paper);
        if (r) {
            text_line(s,2,j+3,r->label,25,fg,paper);
            if (selected(r)) text_char(s,28,j+3,'*',fg,paper);
        }
    }
    text_line(s,0,13,status,30,dim,bg);
    text_line(s,0,14," OK SELECT    MENU CLOSE",30,ink,bar);
    z50_osd_flush(API,s);
}
int sd_menu(void) {
    unsigned picture=REQUEST==PICTURE,live=REQUEST==LIVE;
    REQUEST=0;
    menu_t *m=API->malloc(sizeof *m,0);
    if (!m) return -20;
    int result=sd_read_menu(m);
    if (result<=0) { API->free(m); return result; }
    source_t src;
    if (live || (picture && source3(&src))) {
        result=live_picker(m);
        if (live || !result) { API->free(m); return result; }
    }
    unsigned page=0,cursor=0;
    if (picture) {
        for (unsigned i=0;i<m->n;i++) if (m->row[i].op==CUBE || m->row[i].op==LUT || m->row[i].op==LOG) {
            while (page+1<m->pages && m->page[page+1].first<=i) page++;
            cursor=i-m->page[page].first;
            break;
        }
    }
    const char *status=" < > PAGE       * ACTIVE";
    for (;;) {
        int32_t ids[UI_TASK_COUNT];
        z50_osd_save_t k; k.copy=0;
        API->tk_dly_tsk(100);
        result=-40;
        if (*API->stop_request || !z50_osd(API,&k.s) || k.s.w<720 || k.s.h<480 ||
            ((unsigned)k.s.alpha&3) || (k.s.alpha_stride&3)) break;
        ui_suspend(ids);
        z50_osd_save(API,&k);
        if (!k.copy) { ui_resume(ids); break; }
        unsigned held=~0u, dirty=1;
        row_t *pick=0;
        result=0;
        for (unsigned idle=0;idle<3000 && !*API->stop_request;idle++) {
            if (dirty) { draw(m,&k.s,page,cursor,status); dirty=0; }
            API->tk_dly_tsk(20);
            unsigned keys=z50_keys(API), press=keys & ~held;
            held=keys;
            if (!press) continue;
            if (press&(Z50_MENU|Z50_SHUTTER_HALF|Z50_REC)) break;
            page_t *p=&m->page[page];
            if (press&Z50_OK) { pick=&m->row[p->first+cursor]; break; }
            if (press&(Z50_LEFT|Z50_RIGHT)) {
                page=(page+((press&Z50_RIGHT)?1:m->pages-1))%m->pages;
                cursor=0;
            } else if (press&Z50_DOWN) cursor=(cursor+1)%p->count;
            else if (press&Z50_UP) cursor=(cursor+p->count-1)%p->count;
            dirty=1;
            idle=0;
        }
        for (unsigned i=0;i<40 && (z50_keys(API)&63);++i) API->tk_dly_tsk(20);
        z50_osd_restore(API,&k);
        ui_resume(ids);
        if (!pick || *API->stop_request) break;
        result=sd_apply(pick);
        if (result>=0 && (pick->op==SIZE || pick->op==APP)) break;
        status=result==-52?" SELECT A 3D LUT FIRST":result==-53?" RESULT.R16 EXISTS":
               result==-56?" NO LIVE VIEW FRAME":result==-55?" RENDER FAILED OR STOPPED":
               result<0?" FAILED / CHECK SD OR MODE":
               pick->op==CUBE?" PREVIEW + RGB16 / NO REC":
               pick->op==GRADE?" SAVED RESULT.R16":
               pick->op==PREVIEW?" STILL FRAME / NO REC":pick->op==RATE?" ON NEXT REC CONFIG":
               pick->op==VIEW?" ON NEXT DISPLAY UPDATE":" ON NEXT PICTURE UPDATE";
    }
    API->free(m);
    return result;
}
