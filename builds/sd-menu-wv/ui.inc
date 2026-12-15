
static int selected(const row_t *r) {
    state_t *s=state();
    unsigned a=s?s->active:0;
    if (r->op==GUIDE) return s && s->grid_id?equal(s->grid.name,r->arg):equal(r->arg,"OFF");
    if (r->op==TOGGLE) return s && !(s->prefs.disabled&(1u<<r->value));
    if (r->op==SKIN) { unsigned v[3]; return s && s->prefs.theme==r->owner && colors(r->arg,v) && v[0]==s->prefs.colors[0] && v[1]==s->prefs.colors[1] && v[2]==s->prefs.colors[2]; }
    if (r->op==CUBE) return s && s->cube?equal(s->cube_name,r->arg):equal(r->arg,"OFF");
    if (r->op==RATE) return (s?s->rate:0)==r->value;
    if (r->op==VIEW) return (s?s->assist:0)==r->value;
    if (r->op==LUT || r->op==LOG) {
        if (!a) return equal(r->arg,"OFF");
        return (r->op==LOG)==!!(a&4) && equal(r->arg,s->filename[(a-1)&1]);
    }
    return 0;
}
#include "tabs.inc"
static void draw(const menu_t *m,const z50_osd_t *s,unsigned page,unsigned cursor,const char *status) {
    unsigned ink=m->ink, bg=m->bg;
    unsigned dim=z50_yuv_pair(175,192,211), bar=m->bar;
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
    unsigned req=REQUEST;
    int tabs=req==SD_TABS || req==SD_TABS+1 || req==SD_TABS+2;
    int focus=req==SD_TABS+1 || req==SD_TABS+2?2:tabs;
    unsigned from_top=req==SD_TABS+1, exit_mark=0;
    unsigned picture=REQUEST==PICTURE,live=REQUEST==LIVE;
    REQUEST=0;
    menu_t *m=API->malloc(sizeof *m,0);
    if (!m) return -20;
    int result=sd_read_menu(m);
    if (result<=0) { API->free(m); return result; }
    state_t *active_state=state();
    source_t src;
    if (live || (picture && source3(&src))) {
        result=live_picker(m);
        if (live || !result) { API->free(m); return result; }
    }
    unsigned page=0,cursor=0;
    if ((req&0xffff0000u)==MOD_REQ && (req&65535)) {
        unsigned id=req&65535;
        for (page=1;page<m->pages && m->page[page].id!=id;page++) {}
        if (page==m->pages || state()->hashes[id]!=m->page[page].hash) { API->free(m); return -37; }
        row_t *first=&m->row[m->page[page].first];
        if (m->page[page].count==1 && (first->op==GAME || first->op==APP)) {
            result=sd_apply(first); API->free(m); return result;
        }
    }
    if (picture) {
        for (unsigned i=0;i<m->n;i++) if (m->row[i].op==CUBE || m->row[i].op==LUT || m->row[i].op==LOG) {
            while (page+1<m->pages && m->page[page+1].first<=i) page++;
            cursor=i-m->page[page].first;
            break;
        }
    }
    const char *status=m->invalid?" BAD MODULE / SKIPPED":!(m->enabled&1)?" ALL ADD-ONS OFF":" < > PAGE       * ENABLED";
    for (;;) {
        if (!m->previews) grid_catalog(m);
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
            if (dirty) {
                if (tabs) tab_draw(m,&k,page,cursor,focus,status);
                else draw(m,&k.s,page,cursor,status);
                dirty=0;
            }
            API->tk_dly_tsk(20);
            unsigned keys=z50_keys(API), press=keys & ~held;
            held=keys;
            if (!press) continue;
            idle=0;
            if (press&(Z50_MENU|Z50_SHUTTER_HALF|Z50_REC)) break;
            page_t *p=&m->page[page];
            if (tabs && focus==2) {
                if (press&(Z50_UP|Z50_DOWN)) {
                    /* SD sits between MY MENU (bottom) and PLAYBACK (top).
                     * Same direction as the entry: let Nikon wrap past SD.
                     * Back the way we came: swallow, stay on the entry tab. */
                    unsigned up=(press&Z50_UP)!=0;
                    exit_mark=(up?0x247u:0x248u)|((up!=from_top)?0x10000u:0);
                    break;
                }
                if (press&Z50_LEFT) break;
                if (press&(Z50_RIGHT|Z50_OK)) {focus=1;dirty=1;}
                continue;
            }
            if (tabs && focus) {
                if (press&Z50_LEFT) break;
                if (press&(Z50_OK|Z50_RIGHT)) focus=0;
                else if (press&(Z50_UP|Z50_DOWN)) {
                    page=(page+((press&Z50_DOWN)?1:m->pages-1))%m->pages;
                    cursor=0;
                }
                status=" < BACK    OK SELECT";
                dirty=1;
                continue;
            }
            if (tabs && (press&Z50_LEFT)) { focus=1; dirty=1; continue; }
            if (press&Z50_OK) {
                row_t *r=&m->row[p->first+cursor];
                if (r->op==GUIDE) {
                    const grid_t *g=(m->previews && r->value)?m->previews+r->value-1:0;
                    result=grid_set(state(),r,g);
                    status=result<0?" GRID ERROR / CHECK SD":g->count?" SET / MENU TO EXIT":" GUIDES OFF";
                    dirty=1;
                    result=0;
                    continue;
                }
                pick=r;
                break;
            }
            if (press&(Z50_LEFT|Z50_RIGHT)) {
                page=(page+((press&Z50_RIGHT)?1:m->pages-1))%m->pages;
                cursor=0;
            } else if (press&Z50_DOWN) cursor=(cursor+1)%p->count;
            else if (press&Z50_UP) cursor=(cursor+p->count-1)%p->count;
            dirty=1;
        }
        for (unsigned i=0;i<40 && (z50_keys(API)&63);++i) API->tk_dly_tsk(20);
        z50_osd_restore(API,&k);
        if (exit_mark) {
            /* Publish before the Nikon UI task resumes and reads its queue. */
            state_t *t=state();
            if (t) { t->tab_ms=z50_ms(); barrier(); t->tab_key=exit_mark; }
        }
        ui_resume(ids);
        if (!pick || *API->stop_request) break;
        result=sd_apply(pick);
        if (result>=0 && (pick->op==SIZE || pick->op==APP || pick->op==GAME)) break;
        if (result>=0 && (pick->op==TOGGLE || pick->op==SKIN)) {
            unsigned old=m->page[page].id;
            if (m->previews) { API->free(m->previews); m->previews=0; }
            result=sd_read_menu(m);
            if (result<1) break;
            for (page=0;page<m->pages && m->page[page].id!=old;page++) {}
            if (page==m->pages) page=0;
            if (cursor>=m->page[page].count) cursor=0;
            status=m->enabled&1?" SAVED / REOPEN NIKON MENU":" ALL ADD-ONS OFF";
            result=0;
            continue;
        }
        status=result==-36?" SD SAVE FAILED":result==-52?" SELECT A 3D LUT FIRST":result==-53?" RESULT.R16 EXISTS":
               result==-56?" NO LIVE VIEW FRAME":result==-55?" RENDER FAILED OR STOPPED":
               result==-67?(active_state->direct_on?" D4P ERROR / NOT APPLIED":" H32 ERROR / NOT APPLIED"):
               result<0?" FAILED / CHECK SD OR MODE":
               pick->op==GUIDE?" RETURN TO LIVE VIEW":
               pick->op==CUBE?(!active_state->cube?" LUT OFF / NEXT UPDATE":
                    m->movie && active_state->hue_slot?(active_state->direct_on?" VIDEO ISP4 / NEXT UPDATE":" VIDEO H32 / NEXT UPDATE"):" PREVIEW + RGB16 ONLY"):
               pick->op==GRADE?" SAVED RESULT.R16":
               pick->op==PREVIEW?" STILL FRAME / NO REC":pick->op==RATE?" ON NEXT REC CONFIG":
               pick->op==VIEW?" ON NEXT DISPLAY UPDATE":" ON NEXT PICTURE UPDATE";
    }
    if (m->previews) API->free(m->previews);
    int rc=grid_start(state());
    API->free(m);
    return result?result:rc;
}
