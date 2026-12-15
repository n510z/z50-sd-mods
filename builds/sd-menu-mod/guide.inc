/* SPDX-License-Identifier: GPL-3.0-or-later
 * Guides live only in the LCD GUI plane. Coordinates are thousandths of
 * the visible image. Independent of the H.264 input and the LUT buffers. */
static int coord(char **pp,char sep,unsigned *out) {
    char *p=*pp;
    unsigned v=0;
    if (*p<'0' || *p>'9') return 0;
    while (*p>='0' && *p<='9') {
        v=v*10+*p++-'0';
        if (v>1000) return 0;
    }
    if (*p!=sep) return 0;
    *out=v;
    *pp=p+1;
    return 1;
}
static int grid_parse(grid_t *g,char *buf,unsigned n) {
    unsigned len=0;
    for (unsigned i=0;i<n;i++) {
        if (buf[i]=='\r' && i+1<n && buf[i+1]=='\n') continue;
        if (buf[i]!='\n' && (buf[i]<32 || buf[i]>126)) return 0;
        buf[len++]=buf[i];
    }
    if (!len || buf[len-1]!='\n') buf[len++]='\n';
    buf[len]=0;
    char *p=buf;
    if (len<17) return 0;
    unsigned path=p[3]=='P';
    const char *h=path?"Z50PATH 1|":p[8]=='2'?"Z50GRID 2|":"Z50GRID 1|";
    g->kind=(!path && p[8]=='2');
    while (*h) if (*p++!=*h++) return 0;
    const char *c=p;
    if (!hexcolor(&c,&g->color)) return 0;
    if (path) {
        if (c[0]!='|' || c[1]<'0' || c[1]>'3') return 0;
        g->kind=2+c[1]-'0';
        c+=2;
    }
    if (*c!='\n') return 0;
    p=(char *)c+1;
    g->count=0;
    while (*p) {
        if (*p=='\n') {p++;continue;}
        if (path) {
            unsigned x,y;
            if (g->count>=64 || !coord(&p,',',&x) || !coord(&p,'\n',&y)) return 0;
            g->point[g->count][0]=x;
            g->point[g->count++][1]=y;
            continue;
        }
        if (g->count>=16) return 0;
        unsigned *q=g->line[g->count++];
        for (unsigned i=0;i<4;i++) if (!coord(&p,i==3?'\n':',',q+i)) return 0;
        if (!g->kind && (q[0]>q[2] || q[1]>q[3] || (q[0]!=q[2] && q[1]!=q[3]))) return 0;
    }
    return g->count>path;
}
static unsigned grid_pixel(const z50_osd_t *os,unsigned x,unsigned y,unsigned color,unsigned show) {
    volatile uint32_t *pix=(void *)(os->color+y*os->color_stride+x*2);
    volatile uint8_t *a=os->alpha+y*os->alpha_stride+x;
    if (show && !a[0] && !a[1]) {
        *pix=color;
        a[0]=a[1]=193;
        return 1;
    }
    if (!show && a[0]==193 && a[1]==193 && *pix==color) {
        a[0]=a[1]=0;
        return 1;
    }
    return 0;
}
#include "path.inc"
__attribute__((noinline)) unsigned sd_grid_tick(const grid_t *g,unsigned show) {
    z50_osd_t os;
    source_t src;
    if (!z50_osd(API,&os) || os.w!=720 || os.h!=480 || g->kind>5 || g->count>(g->kind>=2?64:16)) return 0;
    if (show && (!source3(&src) || *(volatile unsigned *)0xd0395ee0u ||
        *(volatile uint8_t *)0xc182c574u!=0)) show=0;
    unsigned h=show?src.h:g->last_h;
    if (h<240 || h>480) return 0;
    unsigned changed=plot_guide(&os,g,show,0,(480-h)/2,360,h,0);
    if (changed) z50_osd_flush(API,&os);
    return show?h:0;
}
static void grid_task(int arg,void *data) {
    (void)arg; (void)data;
    state_t *s=state();
    if (s) {
        grid_t *g=&s->grid;
        while (s->grid_id) {
            unsigned h=sd_grid_tick(g,1);
            if (h && g->last_h && h!=g->last_h) sd_grid_tick(g,0);
            g->last_h=h;
            API->tk_dly_tsk(70);
        }
        sd_grid_tick(g,0);
        barrier();
        s->grid_busy=0;
    }
    API->tk_exd_tsk();
}
/* The SD file service can block while the Nikon UI owns a menu change.
 * Read and validate the catalog before suspending UI tasks. The OK path
 * below never restores the old screen or calls the filesystem. */
static int grid_load(grid_t *next,const char *name) {
    API->bzero(next,sizeof *next);
    if (equal(name,"OFF")) return 0;
    char path[16]="A:\\";
    unsigned i=0;
    do { path[3+i]=name[i]; } while (name[i++]);
    char *buf=API->malloc(1088,0);
    if (!buf) return -20;
    int n=read_sd(path,buf,1025);
    int ok=n>0 && grid_parse(next,buf,n);
    API->free(buf);
    if (!ok) { next->count=0; return -61; }
    copy_field(next->name,name,i);
    return 0;
}
static void grid_catalog(menu_t *m) {
    unsigned count=0;
    for (unsigned i=11;i<m->n;i++) if (m->row[i].op==GUIDE) count++;
    if (!count) return;
    m->previews=API->malloc(count*sizeof(grid_t),0);
    if (!m->previews) return;
    unsigned j=0;
    for (unsigned i=11;i<m->n;i++) {
        row_t *r=&m->row[i];
        if (r->op!=GUIDE) continue;
        if (!grid_load(m->previews+j,r->arg)) r->value=j+1;
        j++;
    }
}
static int grid_set(state_t *s,const row_t *r,const grid_t *next) {
    if (!next || !enabled(s,r->owner)) return -61;
    if (s->grid_id==r->owner && equal(s->grid.name,r->arg) &&
        s->grid.kind==next->kind && s->grid.count==next->count && s->grid.color==next->color) {
        unsigned match=1;
        for (unsigned i=0;i<16;i++) for (unsigned j=0;j<4;j++)
            if (s->grid.line[i][j]!=next->line[i][j]) match=0;
        if (match) return 0;
    }
    s->grid_id=0;
    barrier();
    for (unsigned i=0;i<40 && s->grid_busy;i++) API->tk_dly_tsk(10);
    if (s->grid_busy) return -62;
    if (equal(r->arg,"OFF")) return 0;
    API->memcpy(&s->grid,next,sizeof *next);
    barrier();
    s->grid_id=r->owner;
    return 0;
}
static int grid_start(state_t *s) {
    if (!s || !s->grid_id || s->grid_busy) return 0;
    unsigned t[14];
    API->bzero(t,sizeof t);
    t[1]=0x41; t[2]=(unsigned)grid_task; t[3]=0x26; t[4]=0x4000;
    t[12]=0x4744355a; t[13]=0x444952;
    int id=API->tk_cre_tsk(t);
    if (id<=0) { s->grid_id=0;return -63; }
    s->grid_busy=1;
    barrier();
    if (API->tk_sta_tsk(id,0)<0) {
        s->grid_busy=s->grid_id=0;
        ((int (*)(int))0x10036048u)(id);
        return -64;
    }
    return 0;
}

static int grid_apply(state_t *s,const row_t *r) {
    grid_t next;
    int rc=grid_load(&next,r->arg);
    if (!rc) rc=grid_set(s,r,&next);
    return rc?rc:grid_start(s);
}
