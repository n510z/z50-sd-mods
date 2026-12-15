/* SPDX-License-Identifier: GPL-3.0-or-later
 * C2.60 S144 only. ROM extension, no writable globals. */
#include "z50_text.h"
#include "stock.h"
#include "cube3d.h"
#define API ((const app_api_t *)0x11e17aacu)
#define MAX_ROWS 128
#define MAX_PAGES 12
#define LIMIT 8192
#define CELL ((volatile uint32_t *)0xd0395ef0u)
#define MAGIC 0x314d4453u
#define MODE 0x158e
enum { SIZE, RATE, LUT, LOG, VIEW, APP, CUBE, PREVIEW, GRADE };
typedef struct { char *label, *arg; unsigned op, value; } row_t;
typedef struct { char *title; unsigned first, count; } page_t;
typedef struct {
    unsigned n, pages, accent;
    char *title;
    page_t page[MAX_PAGES];
    row_t row[MAX_ROWS];
    char buf[LIMIT+2];
} menu_t;
typedef struct {
    uint32_t magic;
    char name[12];
    uint16_t curve[3][206];
} nkc_t;
typedef struct {
    uint32_t tag;
    volatile unsigned rate, active, assist;
    nkc_t bank[2];
    uint16_t inverse[2][32];
    char filename[2][13];
    cube_t *cube;
    char cube_name[13];
} state_t;
_Static_assert(__builtin_offsetof(state_t,cube)==2676, "QEMU record ABI");
_Static_assert(sizeof(nkc_t)==1252, "NKC1");
static inline void barrier(void) { __asm__ volatile ("dmb ish" ::: "memory"); }
static state_t *state(void) {
    if (CELL[0]!=MAGIC) return 0;
    barrier();
    unsigned p=CELL[1];
    if (p<0xc0000000u || p>0xdffff000u || (p&3)) return 0;
    state_t *s=(state_t *)p;
    return s->tag==MAGIC?s:0;
}
static state_t *reserve(void) {
    state_t *s=state();
    if (s || CELL[0] || CELL[1]) return s; /* shared with LUTLAB, never take it over */
    s=API->malloc(sizeof *s,0);
    if (!s) return 0;
    API->bzero(s,sizeof *s);
    s->tag=MAGIC;
    CELL[1]=(unsigned)s;
    barrier();
    CELL[0]=MAGIC; /* resident until reboot */
    return s;
}
static int equal(const char *p, const char *q) {
    while (*p && *p==*q) { ++p; ++q; }
    return *p==*q;
}
static int valid_file(const char *p,const char *ext) {
    unsigned n=0;
    while ((*p>='A' && *p<='Z') || (*p>='0' && *p<='9') || *p=='_') { ++p; ++n; }
    return n && n<=8 && equal(p,ext);
}
static unsigned number(char **p) {
    unsigned n=0;
    while (**p>='0' && **p<='9') {
        n=n*10+*(*p)++-'0';
        if (n>180) return 999;
    }
    return n;
}
static int action(row_t *r,char *key) {
    char *a=r->arg;
    if (equal(key,"mode")) {
        r->op=SIZE;
        const char *names[]={"UHD30","UHD25","OG30","OG25"};
        for (unsigned i=0;i<4;i++) if (equal(a,names[i])) { r->value=i; return 1; }
    } else if (equal(key,"rate")) {
        r->op=RATE;
        if (equal(a,"AUTO")) return 1;
        unsigned peak=number(&a);
        if (peak>180 || *a++!='/') return 0;
        unsigned avg=number(&a);
        if (*a || avg<60 || avg>150 || avg>peak) return 0;
        r->value=peak<<16|avg;
        return 1;
    } else if (equal(key,"view")) {
        r->op=VIEW;
        r->value=equal(a,"ON");
        return r->value || equal(a,"OFF");
    } else if (equal(key,"lut") || equal(key,"log")) {
        r->op=equal(key,"log")?LOG:LUT;
        return (r->op==LUT && equal(a,"OFF")) || valid_file(a,".NKC");
    } else if (equal(key,"cube")) {
        r->op=CUBE;
        return equal(a,"OFF") || valid_file(a,".Z3D");
    } else if (equal(key,"preview") || equal(key,"grade")) {
        r->op=equal(key,"preview")?PREVIEW:GRADE;
        return equal(a,r->op==PREVIEW?"LV":"RGB16");
    } else if (equal(key,"app")) {
        r->op=APP;
        return valid_file(a,".NKA");
    }
    return 0;
}
static char *field(char *p) {
    while (*p && *p!='|') ++p;
    if (!*p) return 0;
    *p=0;
    return p+1;
}
static int label(const char *p) {
    unsigned n=0;
    while (*p) { if (*p=='|') return 0; ++p; ++n; }
    return n && n<=25;
}
static int parse(menu_t *m,unsigned len) {
    char *p=m->buf,*end=p+len;
    unsigned line=0;
    page_t *page=0;
    while (p<end) {
        char *key=p;
        while (p<end && *p!='\n' && *p!='\r') {
            if (*p<32 || *p>126) return 0;
            ++p;
        }
        if (p<end && *p=='\r') {
            if (p+1==end || p[1]!='\n') return 0;
            *p++=0;
        }
        *p++=0;
        if (!*key || *key=='#') continue;
        if (!line++) { if (!equal(key,"Z50MENU 1")) return 0; continue; }
        if (equal(key,"end")) return p>=end && page && page->count;
        char *a=field(key);
        if (!a) return 0;
        if (equal(key,"page")) {
            if (!m->title || !label(a) || m->pages>=MAX_PAGES || (page && !page->count)) return 0;
            page=&m->page[m->pages++];
            page->first=m->n;
            page->title=a;
            continue;
        }
        char *name=field(a);
        if (!name || !label(name)) return 0;
        if (equal(key,"theme")) {
            if (m->title) return 0;
            m->title=name;
            if (equal(a,"GOLD")) m->accent=z50_yuv_pair(255,202,44);
            else if (equal(a,"ICE")) m->accent=z50_yuv_pair(106,220,255);
            else if (equal(a,"MINT")) m->accent=z50_yuv_pair(107,242,172);
            else return 0;
            continue;
        }
        if (!page || m->n>=MAX_ROWS) return 0;
        row_t *r=&m->row[m->n++];
        r->label=name; r->arg=a;
        if (!action(r,key)) return 0;
        page->count++;
    }
    return 0;
}
/* A single bounded read, including one extra byte to detect oversize. */
static int read_sd(const char *path,void *buf,unsigned cap) {
    z50_file_t f;
    if (!z50_open_read(API,&f,path)) return -10;
    unsigned got=0;
    API->cache_clean_inval(buf,cap);
    unsigned rc=((unsigned (*)(void*,void*,unsigned,unsigned*))0x102e37b9)(&f,buf,cap,&got);
    API->file_close(&f);
    return rc==Z50_FILE_OK && got<cap?(int)got:-11;
}
__attribute__((noinline)) int sd_read_menu(menu_t *m) {
    API->bzero(m,sizeof *m);
    int n=read_sd("A:\\Z50MENU.TXT",m->buf,LIMIT+1);
    if (n<0) return n;
    return parse(m,n)?(int)m->n:-12;
}
static int load_curve(state_t *s, const row_t *r, const char *path) {
    if (equal(r->arg,"OFF")) { s->active=0; return 0; }
    unsigned b=(s->active&1);
    uint8_t *data=API->malloc(sizeof(nkc_t)+32,0);
    if (!data) return -20;
    int size=read_sd(path,data,sizeof(nkc_t)+1);
    nkc_t *f=(void *)data;
    int ok=size==sizeof *f && f->magic==0x31434b4e;
    for (unsigned ch=0;ok && ch<3;ch++) {
        uint16_t *v=f->curve[ch];
        if (v[205]) ok=0;
        for (unsigned k=0;k<205;k++) {
            if (v[k]>29271) ok=0;
            if (r->op==LOG && (v[k]!=f->curve[0][k] || (k && v[k]<v[k-1]))) ok=0;
        }
    }
    if (ok && r->op==LOG) {
        uint16_t *v=f->curve[0];
        if (v[0] || v[204]!=29271) ok=0;
        for (unsigned i=0,k=1;i<32 && ok;i++) {
            unsigned x=(29271*i+16)/32;
            while (k<204 && v[k]<x) k++;
            unsigned span=v[k]-v[k-1];
            unsigned y=stock[k-1];
            if (span) y+=((x-v[k-1])*(stock[k]-stock[k-1])+span/2)/span;
            s->inverse[b][i]=(y*4096+14635)/29271;
        }
    }
    if (ok) {
        API->memcpy(&s->bank[b],data,sizeof *f);
        unsigned i=0;
        do { s->filename[b][i]=r->arg[i]; } while (r->arg[i++]);
        barrier();
        s->active=(b+1)|(r->op==LOG?4:0);
    }
    API->free(data);
    return ok?0:-21;
}
#include "cube_io.inc"
#include "live.inc"
#include "preview.inc"
__attribute__((noinline)) int sd_apply(const row_t *r) {
    if (API->settings_get(MODE)!=1 || *API->stop_request) return -30;
    if (r->op==SIZE) {
        static const unsigned target[]={0x11e16f09,0x11e1705d,0x11e17305,0x11e17455};
        if (r->value>=4) return -31;
        ((void (*)(void))target[r->value])();
        return 0;
    }
    char path[16]="A:\\";
    if (r->op==CUBE || r->op==APP || r->op==LUT || r->op==LOG) {
        unsigned i=0;
        do { path[3+i]=r->arg[i]; } while (r->arg[i++]);
    }
    if (r->op==APP) return ((int (*)(const char *))0x11e177e9)(path);
    state_t *s=reserve();
    if (!s) return -32;
    if (r->op==CUBE) return load3(s,r->arg,path);
    if (r->op==PREVIEW) return preview3(s);
    if (r->op==GRADE) return grade3(s);
    if (r->op==RATE) s->rate=r->value;
    else if (r->op==VIEW) s->assist=r->value;
    else if (r->op==LUT || r->op==LOG) return load_curve(s,r,path);
    else return -33;
    return 0;
}

/* Use the loader diagnostic word only during dispatch. app_log later owns it. */
#define REQUEST (*(volatile unsigned *)0xd0395eecu)
#define PICTURE 0x31434950u
#define LIVE 0x3145564cu
unsigned sd_live(void) {
    if (API->settings_get(MODE)!=1 || *(volatile unsigned *)0xd0395ee0u==0x314e5552u) return 1;
    REQUEST=LIVE;
    unsigned rc=((int (*)(void))0x11e179ed)();
    if (rc) REQUEST=0;
    return rc;
}
/* Check file availability before consuming Nikon's i key. */
static int try_live(void) {
    source_t v;
    if (API->settings_get(MODE)!=1 || !source3(&v) ||
        *(volatile uint32_t *)0xd0395ee0u) return 0;
    z50_file_t f;
    if (!z50_open_read(API,&f,"A:\\Z50MENU.TXT")) return 0;
    API->file_close(&f);
    return sd_live()==0;
}
/* Movie Picture Control has its own APPLV application. Keep scene 29
 * and the native adjustment, confirmation, navigation and dial handlers. */
unsigned sd_pc_i(unsigned key) {
    if (key==0x1f && *(volatile uint8_t *)0xc182c574u==1 && try_live()) return 0;
    return ((unsigned (*)(unsigned))0x10382b15u)(key);
}
/* Opt-in on SD. Other tiles, photo mode and unconfigured cards stay Nikon. */
unsigned sd_tile_ok(void) {
    volatile const uint8_t *ui=(void *)0xc182c324u;
    if (*(volatile uint8_t *)0xc182c574u==3 && ui[0]==0 && ui[1]==0x35 &&
        *(volatile uint8_t *)0xc202a9d8u==2) {
        unsigned i=*(volatile uint32_t *)0xc18326f8u;
        if (i<12 && ((volatile uint16_t *)0xc202ac4cu)[i]==6) {
            z50_file_t flag;
            if (z50_open_read(API,&flag,"A:\\LUTREC.ON")) {
                API->file_close(&flag);
                if (try_live()) return 0;
            }
        }
    }
    return ((unsigned (*)(void))0x10397225u)();
}
unsigned sd_picture(void) {
    if (API->settings_get(MODE)==1 && *(volatile unsigned *)0xd0395ee0u!=0x314e5552u) {
        REQUEST=PICTURE;
        if (((int (*)(void))0x11e179ed)()!=0) REQUEST=0;
    }
    return 0;
}
static void early_label(unsigned slot, const char *label) {
    const char *text=*(const char *volatile *)(0xc201d9c8+slot*12+4);
    if (text && !*text) ((void (*)(const char *,unsigned,unsigned))0x10413659)(label,slot,0);
}
/* S144 row copy handles Nikon quality and OG first. Preserve its return. */
unsigned sd_rate(unsigned p,unsigned *row,unsigned a,unsigned d) {
    unsigned result=((unsigned (*)(unsigned,unsigned*,unsigned,unsigned))0x11e16a81)(p,row,a,d);
    state_t *s=state();
    early_label(0x3f,"SD MENU");
    early_label(0x40,"SD LUT / LOG");
    if (s && (row[0]==0x08700f00 || row[0]==0x08700c90)) {
        unsigned v=s->rate;
        if (v) { row[5]=(v>>16)*1000000u; row[6]=(v&65535)*1000000u; }
    }
    return result;
}
void sd_tone(unsigned h,const void **tables) {
    if (!tables) return;
    state_t *s=state();
    unsigned a=s?s->active:0;
    barrier();
    if (a && *(volatile unsigned *)0xc24df5f4u!=1) a=0;
    for (unsigned i=0;i<6;i++) if (tables[i]) {
        const void *src=a?s->bank[(a-1)&1].curve[i/2]:tables[i];
        ((void (*)(unsigned,unsigned,unsigned,const void *))0x10112a11)(h,i&1,i/2,src);
    }
}
/* Intercept only LCD/EVF IGTBL in the normal Nikon update, retaining bank,
 * panel calibration, LCC, GTBL, OSD, HDMI and the existing VSYNC sequence. */
__attribute__((used,noinline))
unsigned compose(unsigned obj,unsigned bank,const uint16_t *r,const uint16_t *g,const uint16_t *b) {
    typedef unsigned (*write_fn)(unsigned,unsigned,const uint16_t*,const uint16_t*,const uint16_t*);
    write_fn write=(write_fn)0x10268363;
    state_t *s=state();
    unsigned a=s?s->active:0;
    barrier();
    if (!(a&4) || !s->assist || *(volatile unsigned *)0xc24df5f4u!=1) return write(obj,bank,r,g,b);
    uint16_t out[3][32];
    const uint16_t *in[]={r,g,b};
    for (unsigned c=0;c<3;c++) for (unsigned i=0;i<32;i++) {
        unsigned x=s->inverse[(a-1)&1][i], j=x>>7, t=x&127;
        unsigned l=j<32?in[c][j]:4095, h=j<31?in[c][j+1]:4095;
        out[c][i]=(l*(128-t)+h*t+64)>>7;
    }
    return write(obj,bank,out[0],out[1],out[2]);
}
__attribute__((naked)) void sd_display(void) {
    /* R2 = R, fifth argument B already at SP. Resume at CBNZ with R0 status. */
    __asm__ volatile("ldr r0,[r4,#28]\n add.w r3,r2,#64\n bl compose\n"
                     "movw ip,#0xb1b5\n movt ip,#0x1024\n bx ip\n");
}

#include "ui.inc"
