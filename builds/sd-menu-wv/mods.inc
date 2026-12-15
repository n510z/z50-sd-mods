/* SPDX-License-Identifier: GPL-3.0-or-later
 * Bounded declarative extensions. Read files in task context, never from IRQ. */
#define PREFS 0x3150465au
static unsigned enabled(state_t *s,unsigned id) {
    return id<=10 && !(s->prefs.disabled & (1u|(1u<<id)));
}
static const char *cfgname(unsigned seq) {
    return seq&1 ? "A:\\Z50A.CFG":"A:\\Z50B.CFG";
}
static int readprefs(prefs_t *out,unsigned bank) {
    uint8_t *p=API->malloc(96,0);
    if (!p) return -1;
    int n=read_sd(cfgname(bank),p,33);
    prefs_t *t=(void *)p;
    int ok=n==32 && t->magic==PREFS && (t->generation&1)==bank &&
        t->theme<=10 && t->crc==crc3(p,28);
    if (ok) API->memcpy(out,t,32);
    API->free(p);
    return ok?1:(n==-10?0:-1);
}
static void reconcile(state_t *s,unsigned installed) {
    unsigned off=s->prefs.disabled|~installed;
    if (s->prefs.disabled&1) off=~0u;
    if (off&(1u<<s->grid_id)) s->grid_id=0;
    if (off&(1u<<s->rate_id)) s->rate=0;
    if (off&(1u<<s->tone_id)) s->active=0;
    if (off&(1u<<s->view_id)) s->assist=0;
    if (s->cube && (off&(1u<<s->cube_id))) {
        cube_t *old=s->cube;
        s->hue_slot=0; s->epoch++;
        s->hue_applied[0]=s->hue_applied[1]=0;
        s->cube=0;
        barrier();
        s->cube_name[0]=0;
        API->free(old);
    }
}
static int configure(state_t *s,const row_t *r);
static int hexcolor(const char **p,unsigned *out) {
    unsigned c=0;
    for (unsigned i=0;i<6;i++) {
        unsigned d=*(*p)++;
        if (d>='A' && d<='F') d=d-'A'+10;
        else if (d>='0' && d<='9') d-='0';
        else return 0;
        c=(c<<4)|d;
    }
    *out=z50_yuv_pair(c>>16,c>>8,c);
    return 1;
}
static int colors(const char *a,unsigned *v) {
    return hexcolor(&a,v) && *a++=='/' && hexcolor(&a,v+1) &&
        *a++=='/' && hexcolor(&a,v+2) && !*a && v[0]!=v[1] && v[1]!=v[2];
}
static int configure(state_t *s,const row_t *r) {
    prefs_t *p=API->malloc(96,0);
    if (!p) return -20;
    API->memcpy(p,&s->prefs,32);
    if (r->op==TOGGLE) {
        if (r->value>10) { API->free(p); return -35; }
        p->disabled^=1u<<r->value;
    } else {
        if (!enabled(s,r->owner) || !colors(r->arg,p->colors)) { API->free(p); return -35; }
        p->theme=r->owner;
    }
    p->magic=PREFS;
    p->generation++;
    p->crc=crc3((void *)p,28);
    prefs_t check;
    int ok=z50_save(API,cfgname(p->generation),p,32) &&
        readprefs(&check,p->generation&1)==1 && check.crc==p->crc;
    if (ok) {
        API->memcpy(&s->prefs,p,32);
        reconcile(s,~0u);
        if (s->og_id && !enabled(s,s->og_id) && API->settings_get(MODE)==1) {
            ((void (*)(void))(s->og_mode==2?0x11e16f09u:0x11e1705du))();
            s->og_id=0;
        }
    }
    API->free(p);
    return ok?0:-36;
}
static int present(const char *name) {
    char path[16]; path[0]='A'; path[1]=':'; path[2]='\\';
    unsigned i=0;
    do { path[3+i]=name[i]; } while (name[i++]);
    z50_file_t f;
    if (!z50_open_read(API,&f,path)) return 0;
    API->file_close(&f);
    return 1;
}
static int mod_action(row_t *r,char *key) {
    if (equal(key,"guide")) {
        r->op=GUIDE;
        return equal(r->arg,"OFF") || valid_file(r->arg,".GDE");
    }
    if (equal(key,"skin")) {
        unsigned v[3];
        r->op=SKIN;
        return colors(r->arg,v);
    }
    if (equal(key,"rom")) {
        r->op=GAME;
        return valid_file(r->arg,".NES");
    }
    if (equal(key,"mode")) {
        char *q=r->arg;
        while (*q && *q!=':') q++;
        if (*q) {
            row_t rate; rate.arg=q+1; rate.value=0;
            if (!action(&rate,"rate")) return 0;
            *q=0;
            int ok=action(r,key);
            *q=':';
            return ok;
        }
    }
    return action(r,key);
}
static int parse_mod(menu_t *m,unsigned id,unsigned len) {
    char *p=m->buf[id-1],*end=p+len;
    unsigned first=m->n,count=0,hash=crc3((void *)p,len);
    char *title=0;
    char scope=0;
    while (p<end) {
        char *key=p;
        while (p<end && *p!='\n' && *p!='\r') { if (*p<32 || *p>126) return -1; ++p; }
        if (p<end && *p=='\r') {
            if (p+1>=end || p[1]!='\n') return -1;
            *p++=0;
        }
        *p++=0;
        if (!*key || *key=='#') continue;
        char *a=field(key),*name=a?field(a):0;
        if (!name || !label(name) || !*a) return -1;
        if (!title) {
            if (!equal(key,"Z50MOD 1") || a[1] ||
                (*a!='P' && *a!='V' && *a!='B' && *a!='L')) return -1;
            title=name; scope=*a;
            continue;
        }
        if (equal(key,"bind")) {
            if (equal(a,"FRAME") && equal(name,"MODE") && scope=='V') m->bind[id]|=16;
            else if (equal(a,"SETUP") && equal(name,"PAGE")) m->bind[id]|=4;
            else if (equal(a,"PICTURE") && equal(name,"PAGE") && scope=='L') m->bind[id]|=8;
            else return -1;
            continue;
        }
        if (equal(key,"icon") && equal(name,"TAB")) {
            unsigned ink=0;
            for (unsigned y=0;y<16;y++) {
                unsigned line=0;
                for (unsigned j=0;j<4;j++) {
                    unsigned c=*a++;
                    if (c>='0' && c<='9') c-='0';
                    else if (c>='A' && c<='F') c=c-'A'+10;
                    else return -1;
                    line=(line<<4)|c;
                }
                m->icons[id][y]=line;
                ink|=line;
            }
            if (*a || !ink) return -1;
            continue;
        }
        if (first+count>=MAX_ROWS) return -1;
        row_t *r=&m->row[first+count];
        r->owner=id; r->label=name; r->arg=a; r->value=0;
        if (!mod_action(r,key)) return -1;
        if (scope=='L' && r->op!=CUBE && r->op!=LUT && r->op!=LOG &&
            r->op!=VIEW && r->op!=PREVIEW && r->op!=GRADE) return -1;
        if ((scope=='P'||scope=='B') && r->op!=GUIDE && r->op!=GAME && r->op!=APP && r->op!=SKIN) return -1;
        if (scope=='L' && !m->movie && r->op!=CUBE && r->op!=PREVIEW && r->op!=GRADE) continue;
        if ((r->op==GAME && !present("DENDY.NKA")) ||
            ((r->op==GUIDE || r->op==GAME || r->op==APP || r->op==CUBE || r->op==LUT || r->op==LOG)
            && !equal(a,"OFF") && !present(a))) continue;
        count++;
    }
    if (!title) return -1;
    if (!count) return 0;
    m->installed|=1u<<id;
    m->names[id]=title;
    if ((scope=='P' && m->movie) || (scope=='V' && !m->movie) ||
        !(m->enabled&(1u<<id))) return 1;
    page_t *g=&m->page[m->pages++];
    g->title=title; g->id=id; g->first=first; g->count=count; g->hash=hash;
    m->n+=count;
    return 1;
}
__attribute__((noinline)) int sd_read_menu(menu_t *m) {
    state_t *s=reserve();
    if (!s || s->scanning) return -32;
    s->scanning=1;
    /* First native entry can coincide with FAT becoming ready. Retry
     * the empty scan once, before publishing any descriptors or prefs.
     * No polling in the rate/IMP paths and no USB initialization. */
    unsigned retry=!s->first_scan_complete;
rescan:
    API->bzero(m,sizeof *m);
    prefs_t a,b;
    int x=readprefs(&a,0),y=readprefs(&b,1);
    if (x==1 || y==1) API->memcpy(&s->prefs,
        (x==1 && (y!=1 || (int)(a.generation-b.generation)>0))?&a:&b,32);
    else {
        API->bzero(&s->prefs,32);
        if (x<0 || y<0) s->prefs.disabled=1;
    }
    m->movie=API->settings_get(MODE);
    m->enabled=(s->prefs.disabled&1)?0:~s->prefs.disabled;
    m->title="Z50 / SD ADD-ONS";
    m->accent=z50_yuv_pair(255,202,44);
    m->bg=z50_yuv_pair(14,20,30);
    m->bar=z50_yuv_pair(36,48,66);
    m->ink=z50_yuv_pair(244,248,252);
    m->page[0].title="SETTINGS"; m->pages=1;
    m->n=11;
    for (unsigned id=1;id<=10;id++) {
        char path[]="A:\\MOD00.Z50";
        path[6]+=(id==10); path[7]+=id%10;
        int n=read_sd(path,m->buf[id-1],1025);
        if (n==-10) continue;
        if (n<1 || parse_mod(m,id,n)<0) m->invalid|=1u<<id;
    }
    if (retry && !m->installed && !m->invalid) {
        retry=0;
        API->tk_dly_tsk(60);
        goto rescan;
    }
    s->first_scan_complete=1;
    /* Remember the SD capability across selector changes. The actual
     * firmware writer still checks the live movie switch on every upload. */
    direct_scan(s,present("DIRECT4.ON"));
    s->hue_enabled=s->direct_on || present("HUE32.ON");
    if (!s->hue_enabled) {
        s->hue_slot=0; s->epoch++;
        s->hue_applied[0]=s->hue_applied[1]=0;
    }
    unsigned count=0;
    for (unsigned id=0;id<=10;id++) {
        if (id && !m->names[id]) continue;
        row_t *r=&m->row[count++];
        r->label=id?m->names[id]:"ALL ADD-ONS";
        r->op=TOGGLE; r->value=id;
    }
    m->page[0].count=count;
    if (s->prefs.theme && (m->installed&m->enabled&(1u<<s->prefs.theme))) {
        m->accent=s->prefs.colors[0]; m->bg=s->prefs.colors[1]; m->ink=s->prefs.colors[2];
        m->bar=m->bg;
    }
    reconcile(s,m->installed);
    s->scanning=0;
    return m->pages;
}
static int has_cubes(void) {
    menu_t *m=API->malloc(sizeof *m,0);
    if (!m) return 0;
    int yes=0;
    if (sd_read_menu(m)>0) for (unsigned i=11;i<m->n;i++)
        if ((m->row[i].op==CUBE || m->row[i].op==LOG) && !equal(m->row[i].arg,"OFF")) { yes=1; break; }
    API->free(m);
    return yes;
}
