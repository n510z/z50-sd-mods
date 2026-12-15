// SPDX-License-Identifier: GPL-3.0-or-later
#include <stdint.h>
#include "fw/app_api.h"
typedef volatile unsigned vu;
#define API ((const app_api_t *)0x11e17aac)
#define R(a) (*(vu *)(a))
#define MODE R(0xc24df5f4)
#define RUN (R(0xd0395ee0)==0x314e5552u)
#define REQ R(0xd0395eec)
#define S ((vu *(*)(void))0x11e19671)
#define REC (*(volatile uint8_t*)0xc18c0609)
#define REFRESH ((void (*)(vu *))0x11e1e7d5)
#define VALID ((int (*)(unsigned))0x11e1e769)
#define DROP ((void (*)(vu *))0x11e1eb2d)
#define TRY ((int (*)(void))0x11e1c8bd)
#define SCAN ((int (*)(void *))0x11e1ee41)
#define LAUNCH ((int (*)(void))0x11e179ed)
#define DELAY(ms) API->tk_dly_tsk(ms)

// Only reached after Nikon Picture Control tile/key identification.
// No recursive starts during shutdown. Never free a menu owned by a running task.
__attribute__((section(".entry"))) int tile(void) {
    unsigned mode=MODE;
    if (mode>1 || REC) return 0;
    for(unsigned n=0;n<9;n++){
        if (n) DELAY(12);
        if (MODE!=mode || REC) return 1;
        vu *s=S();
        if (RUN || (s && s[0xb04/4]) || API->settings_get(0x158e)!=mode) continue;
        unsigned surface[10];
        if (!((int (*)(void *))0x11e19cc1)(surface)) continue;
        if (TRY() || RUN) return 1;
        s=S();
        if(s && s[0x1364/4]) DROP(s);
        if(!s || !s[0x1338/4]) return 0;
        break;
    }
    if(RUN || MODE!=mode || REC || API->settings_get(0x158e)!=mode) return 1;
    vu *s=S();
    if(s && s[0xb04/4]) return 1;
    // The normal SD list needs no live YUV plane. Use the parsed owner ID,
    // never a cached tab number. Do not intercept cards with no usable LUT.
    unsigned *m=API->malloc(0x34ec,0);
    if(!m) return 0;
    int rc=SCAN(m);
    s=S();
    unsigned owner=0;
    if(rc>0 && s && s[0x1338/4] && m[0]<=128 && s[0x1364/4]==(unsigned)m){
        for(unsigned i=11;i<m[0];i++){
            unsigned *r=m+64+i*5;
            if(r[2]==6 && r[4]>0 && r[4]<=10){owner=r[4];break;}
        }
    }
    if(owner){
        unsigned hash=0;
        for(unsigned j=1;j<m[1] && j<11;j++){
            if(m[7+5*j]==owner) {hash=m[8+5*j];break;}
        }
        if(hash) s[0x2b0+owner]=hash;
        else owner=0;
    }
    if(s && s[0x1364/4]==(unsigned)m) DROP(s); else API->free(m);
    if(!owner) return 0;
    if(!RUN && MODE==mode && !REC){
        REQ=0x53440000u|owner;
        if(LAUNCH()) REQ=0;
    }
    return 1;
}

// A full ISP reconfiguration may replace the active handle between previews.
// The original validation is repeated immediately before the sparse pass.
unsigned current(vu *d){
    unsigned h=d[0x660/4];
    if(VALID(h)) return h;
    h=R(0xc180afc8);
    return VALID(h)?h:R(0xc180afcc);
}

void resume(void *tasks) {
    ((void (*)(void *))0x11e194f5)(tasks);
    vu *s=S();
    if(!s || !s[0x1338/4] || MODE>1 || REC) return;
    unsigned epoch=s[0x133c/4],mode=MODE;
    // A slot number is not a generation. Reapply after UI resumes even if
    // the previous preview used the same slot. Abort on newer selections.
    for(unsigned n=0;n<7;n++){
        if(n) DELAY(24);
        if(MODE!=mode || REC || s[0x133c/4]!=epoch || s[0xb04/4]) break;
        if (!s[0x1350/4] && !s[0x136c/4]) break;
        vu *d=(vu *)s[0x1334/4];
        if(!d || s[0x1370/4] || d[0x670/4] || !VALID(current(d))) continue;
        REFRESH(s);
        if(s[0x136c/4]==s[0x1350/4]) break;
    }
}

// The first full native ISP upload can precede the SD scan. WX previously
// recovered only hue sectors. Snapshot the other stock groups at that same
// point, once, before any trial. Do not sample already graded registers.
typedef struct {
    unsigned matrix[5], rgb[6][33], gain[4][129];
    unsigned *r[6], *g[4];
} Baseline;
static int read_groups(Baseline *b){
    static const unsigned short rgb[]={0x49f0,0x4a74,0x4afc,0x4b80,0x4c08,0x4c8c};
    static const unsigned short gain[]={0x5134,0x533c,0x5544,0x574c};
    unsigned packed[5];
    for(unsigned i=0;i<5;i++)packed[i]=R(0x20380b00+i*4);
    if(!packed[0] || packed[0]==0xffffffffu)return 0;
    // CMAT packs [0,9,2,1,4,3,6,5,8,7], signed 13-bit except offset 9.
    for(unsigned i=0;i<5;i++){
        unsigned j=(i+1)%5;
        int lo=(int)(packed[i]<<19)>>19;
        int hi=i==4?(int)(packed[0]>>16)&32767:(int)(packed[j]<<3)>>19;
        b->matrix[i]=(lo&65535)|((unsigned)hi<<16);
    }
    for(unsigned i=0;i<6;i++){
        b->r[i]=b->rgb[i];
        for(unsigned j=0;j<33;j++){
            unsigned v=R(0x20380000+rgb[i]+j*4);
            if((v&0xf000f000u) && j<32)return 0;
            b->rgb[i][j]=v;
        }
        if((b->rgb[i][32]&4095)<1024)return 0;
    }
    for(unsigned i=0;i<4;i++){
        b->g[i]=b->gain[i];
        for(unsigned j=0;j<129;j++){
            unsigned v=R(0x20380000+gain[i]+j*4);
            if((v&0xc000c000u) && j<128)return 0;
            b->gain[i][j]=v;
        }
        if(!b->gain[i][64])return 0;
    }
    return 1;
}
#define PASS ((unsigned (*)(unsigned,unsigned *,unsigned,unsigned))0x11e1bcb9)
unsigned seed(unsigned h,unsigned *p,unsigned init,unsigned token){
    if(!p[26])return PASS(h,p,init,token);
    vu *s=S();
    if(!s || !VALID(h) || s[0x136c/4])return 0;
    vu *d=(vu*)s[0x1334/4];
    if(!d || d[0x670/4] || d[0x2694/4])return 0;
    if(d[0x664/4])return PASS(h,p,init,token);
    unsigned epoch=s[0x133c/4];
    Baseline *b=API->malloc(sizeof(Baseline),0);
    if(!b)return 0;
    int valid=read_groups(b);
    unsigned result=0;
    if(VALID(h) && !d[0x670/4] && !d[0x664/4] && !s[0x136c/4] && s[0x133c/4]==epoch){
        if(valid){
            p[21]=(unsigned)b->matrix;
            p[25]=(unsigned)b->r;
            p[30]=(unsigned)b->g;
            result=PASS(h,p,init,token);
        }
    }
    API->free(b);
    return result;
}

// YA: live picker status. A native upload can arrive long after a row
// was loaded. Retry only the existing colour-only refresh, never a full
// ISP config. Keep key polling and the normal cancel/restore path alive.
#define PENDING 128u
#define EXPIRED 129u
static int direct(unsigned effect){ return ((effect>>3)&7)>=3; }
static unsigned status(vu *s,vu *d,unsigned epoch,unsigned effect) {
    if(!d || d[0x670/4] || d[0x668/4]!=epoch || d[0x2694/4]!=effect) return 0;
    unsigned groups=d[0x66c/4];
    if(direct(effect) && (!VALID(d[0x660/4]) || s[0x1354/4]))return 0;
    __asm__ volatile("dmb ish":::"memory");
    return s[0x133c/4]==epoch && s[0x1350/4]==effect && !d[0x670/4] ? groups : 0;
}
unsigned poll_isp(vu *s,int error,unsigned idle,unsigned bypass) {
    if(REC || MODE>1) return EXPIRED;
    unsigned effect=s[0x1350/4], epoch=s[0x133c/4];
    vu *d=(vu*)s[0x1334/4];
    unsigned flags=status(s,d,epoch,effect);
    if(error || bypass || !direct(effect) || flags==15) return flags;
    if(idle>=400) return EXPIRED;
    if(!(idle&3) && d && !s[0x1370/4] && !d[0x670/4] && !s[0x1354/4] &&
       !s[0xb04/4] && VALID(current(d)) && s[0x133c/4]==epoch && !REC) {
        REFRESH(s);
        if(status(s,d,epoch,effect)==15) return 15;
    }
    return PENDING;
}
unsigned poll_keys(vu *s, unsigned previous) {
    DELAY(30);
    unsigned keys=((unsigned(*)(void))0x11e1c71b)();
    if((keys&16) && (previous==PENDING || REC ||
       (direct(s[0x1350/4]) && status(s,(vu*)s[0x1334/4],s[0x133c/4],s[0x1350/4])!=15)))
        keys&=~16u;
    return keys;
}
