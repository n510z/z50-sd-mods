/* SPDX-License-Identifier: GPL-3.0-or-later
 * C2.60 S156 only. ROM extension, no writable globals. */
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
/* S156 uses loader.c's RUN1 protocol. Before the first task the words at
 * NKA_STATE are uninitialised (including the stop flag). Do not clear them:
 * the loader owns this mailbox and resets STOP before publishing RUN1.
 * Native mode actions can also call sd_apply outside the loader task. */
static inline int loader_running(void) {
    return *(volatile const uint32_t *)0xd0395ee0u==0x314e5552u;
}
enum { SIZE, RATE, LUT, LOG, VIEW, APP, CUBE, PREVIEW, GRADE, SKIN, GAME, TOGGLE, GUIDE };
typedef struct { char *label, *arg; unsigned op, value, owner; } row_t;
typedef struct { char *title; unsigned first, count, id, hash; } page_t;
typedef struct {
    unsigned count,color,last_h;
    union { unsigned line[16][4]; uint16_t point[64][2]; };
    char name[13];
    unsigned kind;
} grid_t;
typedef struct {
    unsigned n, pages, accent;
    char *title;
    page_t page[MAX_PAGES];
    row_t row[MAX_ROWS];
    char buf[10][1026];
    unsigned installed, enabled, invalid, movie;
    unsigned bg, ink, bar;
    char *names[11];
    uint16_t icons[11][16];
    unsigned bind[11];
    grid_t *previews;
} menu_t;
typedef struct {
    uint32_t magic;
    char name[12];
    uint16_t curve[3][206];
} nkc_t;
typedef struct {
    unsigned magic, generation, disabled, theme, colors[3], crc;
} prefs_t;
typedef struct {
    unsigned rows[54][7],events[54],actions[11][64];
} native_t;
typedef struct {
    uint32_t tag;
    volatile unsigned rate, active, assist;
    nkc_t bank[2];
    uint16_t inverse[2][32];
    char filename[2][13];
    cube_t *cube;
    char cube_name[13];
    unsigned rate_id, cube_id, tone_id, view_id, og_id, og_mode;
    prefs_t prefs;
    unsigned hashes[11];
    native_t *native[5];
    const char *argument;
    unsigned scanning;
    char labels[16][52];
    struct { unsigned owner,mode; char arg[24]; } profiles[5];
    volatile unsigned grid_id,grid_busy;
    grid_t grid;
    volatile unsigned monitor_epoch,monitor_busy;
    void *volatile monitor_data;
    unsigned monitor_enabled, hue_enabled;
    volatile unsigned hue_slot,hue_applied[2];
    int16_t sectors[2][6][32];
    unsigned first_scan_complete;
    struct direct *volatile pipeline;
    volatile unsigned direct_on,epoch;
    /* WV: one-shot verdict for the Nikon key that leaves the SD tab.
     * Low 16 bits = tab event (0x247 up, 0x248 down), bit 16 = swallow. */
    volatile unsigned tab_key,tab_ms;
} state_t;
_Static_assert(__builtin_offsetof(state_t,cube)==2676, "QEMU record ABI");
_Static_assert(sizeof(nkc_t)==1252, "NKC1");
static inline void barrier(void) { __asm__ volatile ("dmb ish" ::: "memory"); }
static state_t *state(void) {
    if (CELL[0]!=MAGIC) return 0;
    barrier();
    unsigned p=CELL[1];
    if (p<0xc0000000u || p>0xe0000000u-sizeof(state_t) || (p&3)) return 0;
    state_t *s=(state_t *)p;
    return s->tag==MAGIC?s:0;
}
/* LUTLAB (USB lab tool) publishes 'LUT1' 'LUT2' 'LUT3' 'L4T8': low byte 'L'
 * and an aligned RAM pointer, written before its tag. */
static int lutlab_cell(unsigned tag,unsigned ptr) {
    return (tag&0xffu)==0x4cu && ptr>=0xc0000000u && ptr<0xe0000000u && !(ptr&3);
}
static state_t *reserve(void) {
    state_t *s=state();
    if (s) return s;
    /* Separate from the loader's four initialized words. Stock firmware never
     * writes this pair: it keeps its power-on content all session. WP..WU took
     * it only within 4 flipped bits of 0x55555555 (cold RAM 55554555 55555555),
     * but on 2026-12-15 after a long power-off the camera held d55d654c 5ddcdd7d
     * (7 and 8 bits) and WU refused all add-ons and LUTs. Noise can look like
     * any value, including a RAM pointer, so only refuse known owners: our own
     * tag with a damaged block, and LUTLAB. */
    unsigned tag=CELL[0], ptr=CELL[1];
    if (tag==MAGIC || lutlab_cell(tag,ptr)) return 0;
    s=API->malloc(sizeof *s,0);
    if (!s) return 0;
    API->bzero(s,sizeof *s);
    if (CELL[0]!=tag || CELL[1]!=ptr) { API->free(s); return state(); }
    s->tag=MAGIC;
    CELL[1]=(unsigned)s;
    barrier();
    CELL[0]=MAGIC; /* resident until reboot */
    return s;
}
/* C2.60 has SCTLR.A set. Text fields start at arbitrary byte offsets.
 * The firmware copy primitive performs word loads even for a .GDE name. */
static void copy_field(char *dst,const char *src,unsigned length) {
    const volatile unsigned char *p=(const volatile unsigned char *)src;
    for (unsigned i=0;i<length;i++) dst[i]=p[i];
}
/* Small aggregate copies emitted by GCC in strict alignment mode. */
void *memcpy(void *dest,const void *src,__SIZE_TYPE__ n) {
    copy_field(dest,src,n);
    return dest;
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
/* A single bounded read, including one extra byte to detect oversize. */
static int read_sd(const char *path,void *buf,unsigned cap) {
    z50_file_t f;
    if (!z50_open_read(API,&f,path)) return -10;
    unsigned got=0;
    /* MOD slots start 1026 bytes apart. Do not DMA into a shifted slot. */
    void *tmp=((unsigned)buf&31)?API->malloc(cap+64,0):0;
    if (!tmp && ((unsigned)buf&31)) { API->file_close(&f); return -20; }
    void *dst=tmp?(void *)(((unsigned)tmp+31)&~31u):buf;
    API->cache_clean_inval(dst,cap);
    unsigned rc=((unsigned (*)(void*,void*,unsigned,unsigned*))0x102e37b9)(&f,dst,cap,&got);
    API->file_close(&f);
    if (tmp) {
        if (rc==Z50_FILE_OK && got<cap) copy_field(buf,dst,got);
        API->free(tmp);
    }
    return rc==Z50_FILE_OK && got<cap?(int)got:-11;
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
static int effects_choose(state_t *s,const cube_t *cube,const char *name);
#include "cube_io.inc"
#include "direct.inc"
#include "mods.inc"
#include "live.inc"
#include "preview.inc"
#include "guide.inc"
/* WT never launches the coarse OSD worker, even with a legacy MONITOR.ON. */
#include "sectors.inc"
__attribute__((noinline)) int sd_apply(const row_t *r) {
    unsigned movie=API->settings_get(MODE);
    if (movie>1 || (loader_running() && *API->stop_request) || (!movie && r->op!=CUBE && r->op!=PREVIEW && r->op!=GRADE && r->op!=APP && r->op!=GAME && r->op!=GUIDE && r->op!=SKIN && r->op!=TOGGLE)) return -30;
    state_t *s=reserve();
    if (!s) return -32;
    if (r->op==TOGGLE || r->op==SKIN) return configure(s,r);
    if (!enabled(s,r->owner)) return -34;
    if (r->op==GUIDE) return grid_apply(s,r);
    if (r->op==SIZE) {
        static const unsigned target[]={0x11e16f09,0x11e1705d,0x11e17305,0x11e17455};
        if (r->value>=4) return -31;
        s->og_id=r->value>=2?r->owner:0;
        s->og_mode=r->value;
        char *arg=r->arg;
        while (*arg && *arg!=':') arg++;
        if (*arg) {
            row_t rate; rate.arg=arg+1; rate.value=0;
            if (!action(&rate,"rate")) return -31;
            s->rate=rate.value;
            s->rate_id=r->owner;
        }
        ((void (*)(void))target[r->value])();
        return 0;
    }
    char path[16]; path[0]='A'; path[1]=':'; path[2]='\\';
    if (r->op==GAME || r->op==CUBE || r->op==APP || r->op==LUT || r->op==LOG) {
        unsigned i=0;
        do { path[3+i]=r->arg[i]; } while (r->arg[i++]);
    }
    if (r->op==APP) return ((int (*)(const char *))0x11e177e9)(path);
    if (r->op==GAME) {
        s->argument=path;
        int rc=((int (*)(const char *))0x11e177e9)("A:\\DENDY.NKA");
        s->argument=0;
        return rc;
    }
    if (r->op==CUBE) {
        int rc=load3(s,r->arg,path);
        if (!rc) {s->cube_id=r->owner;if (s->cube) s->active=0;}
        return rc;
    }
    if (r->op==PREVIEW) return preview3(s);
    if (r->op==GRADE) return grade3(s);
    if (r->op==RATE) { s->rate=r->value; s->rate_id=r->owner; }
    else if (r->op==VIEW) { s->assist=r->value; s->view_id=r->owner; }
    else if (r->op==LUT || r->op==LOG) { int rc=load_curve(s,r,path); if (!rc) {s->tone_id=r->owner;if (s->active && s->cube) load3(s,"OFF",0);} return rc; }
    else return -33;
    return 0;
}

/* Use the loader diagnostic word only during dispatch. app_log later owns it. */
#define REQUEST (*(volatile unsigned *)0xd0395eecu)
#define PICTURE 0x31434950u
#define LIVE 0x3145564cu
unsigned sd_live(void) {
    if (API->settings_get(MODE)>1 || loader_running()) return 1;
    REQUEST=LIVE;
    unsigned rc=((int (*)(void))0x11e179ed)();
    if (rc) REQUEST=0;
    return rc;
}
/* Check file availability before consuming Nikon's i key. */
static int try_live(void) {
    source_t v;
    if (API->settings_get(MODE)>1 || (!source3(&v) && !source3(&v)) ||
        loader_running()) return 0;
    if (!has_cubes()) return 0;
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
            if (try_live()) return 0;
        }
    }
    return ((unsigned (*)(void))0x10397225u)();
}
unsigned sd_picture(void) {
    if (API->settings_get(MODE)==1 && !loader_running()) {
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
    if (s) {
        early_label(0x3f,"SD ADD-ONS");
        early_label(0x40,"SD LUT / LOG");
    }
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

#include "native.inc"
#include "ui.inc"
