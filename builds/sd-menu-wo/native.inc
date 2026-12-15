/* SPDX-License-Identifier: GPL-3.0-or-later */
#define MOD_REQ 0x53440000u
int sd_invoke(unsigned fn) {
    state_t *s=state();
    const char *arg=s?s->argument:0;
    return ((int (*)(const app_api_t *,unsigned,const char *))fn)(API,arg!=0,arg);
}
static unsigned request_mod(unsigned id) {
    if (*(volatile unsigned *)0xd0395ee0u) return 0;
    REQUEST=MOD_REQ|id;
    if (((int (*)(void))0x11e179ed)()) REQUEST=0;
    return 0;
}
#define HANDLER(N) static unsigned open##N(void) { return request_mod(N); }
HANDLER(0) HANDLER(1) HANDLER(2) HANDLER(3) HANDLER(4) HANDLER(5)
HANDLER(6) HANDLER(7) HANDLER(8) HANDLER(9) HANDLER(10)
static unsigned (*const handlers[])(void)={open0,open1,open2,open3,open4,open5,open6,open7,open8,open9,open10};
static unsigned const ram[]={0xc187bcf8,0xc187eae8,0xc187d0d8,0xc187c040,0xc187bd58};
static int set_label(state_t *s,unsigned id,const char *text) {
    unsigned slot=0x42+id;
    const char *prev=*(const char *volatile *)(0xc201d9c8+12*slot+4);
    if (!prev || (*prev && !equal(prev,s->labels[id]) && !equal(prev,text))) return 0;
    unsigned j=0;
    do { s->labels[id][j]=text[j]; } while (text[j++]);
    ((void (*)(const char *,unsigned,unsigned))0x10413659)(text,slot,0);
    return 1;
}
/* Five separate, reserved label slots after the module names.
 * A callback revalidates the exact module on SD before dispatch. */
static unsigned frame_profile(unsigned n) {
    state_t *s=state();
    if (!s || n>=5 || *(volatile unsigned *)0xd0395ee0u) return 0;
    unsigned owner=s->profiles[n].owner;
    if (!owner || owner>10) return 0;
    menu_t *m=API->malloc(sizeof *m,0);
    if (!m) return 0;
    if (sd_read_menu(m)>0 && m->movie==1 && (m->bind[owner]&16)) {
        for (unsigned i=1;i<m->pages;i++) {
            page_t *p=m->page+i;
            if (p->id!=owner || p->hash!=s->hashes[owner]) continue;
            for (unsigned j=0;j<p->count;j++) {
                row_t *r=m->row+p->first+j;
                if (r->op==SIZE && r->value==s->profiles[n].mode &&
                    equal(r->arg,s->profiles[n].arg) && equal(r->label,s->labels[11+n])) {
                    row_t pick=*r;
                    pick.arg=s->profiles[n].arg;
                    pick.label=s->labels[11+n];
                    API->free(m);
                    sd_apply(&pick);
                    return 0;
                }
            }
        }
    }
    API->free(m);
    return 0;
}
#define FRAME_FN(N) static unsigned profile##N(void) { return frame_profile(N); }
FRAME_FN(0) FRAME_FN(1) FRAME_FN(2) FRAME_FN(3) FRAME_FN(4)
static unsigned (*const frames[])(void)={profile0,profile1,profile2,profile3,profile4};
static unsigned append_profiles(menu_t *m,state_t *s,native_t *v,unsigned total) {
    unsigned count=0;
    API->bzero(s->profiles,sizeof s->profiles);
    if (m->movie!=1) return total;
    for (unsigned i=1;i<m->pages;i++) {
        page_t *p=m->page+i;
        if (!(m->bind[p->id]&16)) continue;
        for (unsigned j=0;j<p->count && count<5;j++) {
            row_t *r=m->row+p->first+j;
            if (r->op!=SIZE) continue;
            unsigned len=0;
            while (r->arg[len] && len<23) len++;
            if (len>=23) continue;
            unsigned n=count++;
            if (!set_label(s,11+n,r->label)) continue;
            unsigned *ev=v->actions[n],*row=v->rows[total];
            API->memcpy(ev,(void *)0x11e17da0,256);
            ev[6*4+1]=ev[7*4+1]=ev[12*4+1]=(unsigned)frames[n];
            row[0]=0x4d+n;row[1]=row[2]=65535;row[3]=1;
            row[4]=0x1200;row[5]=65535;row[6]=0x23b0+n;
            v->events[total++]=(unsigned)ev;
            s->hashes[p->id]=p->hash;
            s->profiles[n].owner=p->id;
            s->profiles[n].mode=r->value;
            copy_field(s->profiles[n].arg,r->arg,len+1);
        }
    }
    return total;
}
/* Original rows stay first. Rebuild on entry when Nikon supplies a descriptor.
 * Reject unknown layouts and avoid issuing file reads while the app owns the UI. */
int sd_mount(unsigned index,unsigned *ctx) {
    if (index>=5 || (unsigned)ctx!=ram[index] || *(volatile unsigned *)0xd0395ee0u) return -1;
    const unsigned *base=(void *)(0x11d8936cu+(unsigned)ctx-0xc187bd58u);
    unsigned stock=base[5]&65535;
    if (stock>42 || ctx[0]!=base[0] || ctx[2]!=base[2]) return -2;
    state_t *s=reserve();
    if (!s) return -3;
    native_t *v=s->native[index];
    if (ctx[3]!=base[3] && (!v || ctx[3]!=(unsigned)v->rows)) return -4;
    menu_t *m=API->malloc(sizeof *m,0);
    if (!m) return -20;
    int n=sd_read_menu(m);
    if (n<0) { API->free(m); return n; }
    if (!v) {
        v=API->malloc(sizeof *v,0);
        if (!v) { API->free(m); return -20; }
        s->native[index]=v;
    }
    unsigned total=stock;
    ctx[5]=base[5]; barrier();
    ctx[3]=base[3]; ctx[4]=base[4];
    API->memcpy(v->rows,(void *)base[3],stock*28);
    API->memcpy(v->events,(void *)base[4],stock*4);
    if (index==4) total=append_profiles(m,s,v,total);
    else for (unsigned pg=0;pg<m->pages;pg++) {
        const page_t *p=&m->page[pg];
        unsigned id=p->id;
        if ((index==0 && !m->movie) || (index==1 && m->movie)) continue;
        if (index==3) {
            int image=0;
            for (unsigned j=0;j<p->count;j++) {
                unsigned op=m->row[p->first+j].op;
                if (op==CUBE || op==LUT || op==LOG) image=1;
            }
            if (!image && !(m->bind[id]&8)) continue;
        } else if (!m->installed && !m->invalid) continue;
        if (index==2 && id && !(m->bind[id]&4)) continue;
        if (!set_label(s,id,id?p->title:"SD ADD-ONS")) continue;
        unsigned *ev=v->actions[id],*row=v->rows[total];
        API->memcpy(ev,(void *)0x11e17da0,256);
        ev[6*4+1]=ev[7*4+1]=ev[12*4+1]=(unsigned)handlers[id];
        row[0]=0x42+id; row[1]=row[2]=65535; row[3]=(index==3);
        row[4]=0x1200; row[5]=65535; row[6]=0x2360+index*16+id;
        v->events[total++]=(unsigned)ev;
        s->hashes[id]=p->hash;
    }
    if (total>stock) {
        ctx[3]=(unsigned)v->rows; ctx[4]=(unsigned)v->events; barrier();
        ctx[5]=(base[5]&0xffff0000u)|total;
    }
    API->free(m);
    return total-stock;
}
#define ROOT_INIT(NAME,INDEX,OLD) \
    unsigned NAME(unsigned *obj,unsigned b,unsigned c,unsigned d) { \
        if (obj && obj[10]==ram[INDEX]) sd_mount(INDEX,(void *)obj[10]); \
        return ((unsigned (*)(unsigned *,unsigned,unsigned,unsigned))OLD)(obj,b,c,d); \
    }
ROOT_INIT(sd_video,0,0x1042b6c9u)
ROOT_INIT(sd_photo,1,0x1043e417u)
ROOT_INIT(sd_setup,2,0x1046e3a7u)
ROOT_INIT(sd_pc_page,3,0x1042d423u)

ROOT_INIT(sd_frame_page,4,0x11e17d85u)
