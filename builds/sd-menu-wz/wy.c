// SPDX-License-Identifier: GPL-3.0-or-later
// Nikon Z50 2.60, WX only. WX owns the parser, CFG journal and ISP tables.
#include <stdint.h>
#include "fw/app_api.h"
#define API ((const app_api_t *)0x11e17aac)
#define WX_STATE ((volatile unsigned *(*)(void))0x11e19671)
#define WX_RESERVE ((volatile unsigned *(*)(void))0x11e1a4b9)
#define WX_PARSE ((int (*)(void *))0x11e13b99)
#define PRESENT ((int (*)(const char *))0x11e1a7d5)
#define REG(a) (*(volatile unsigned *)(a))
#define MOVIE REG(0xc24df5f4)
#define RUN (REG(0xd0395ee0)==0x314e5552u)
#define SCANNING (0xb04/4)
#define RESTORED (0x135c/4)
#define WORK (0x1360/4)
#define MENU_BYTES 0x34ec
static inline void sync_wy(void){__asm__ volatile("dmb ish" ::: "memory");}

// Only accept complete SD pairs. Keep the original bounded 8.3 parser.
int wy_present(const char *s) {
    if (!PRESENT(s)) return 0;
    unsigned n=0;
    while (n<=8 && s[n] && s[n]!='.') ++n;
    if (!n || n>8 || s[n]!='.' || s[n+1]!='Z' || s[n+2]!='3' || s[n+3]!='D') return 1;
    char name[13];
    for(unsigned j=0;j<n;j++) name[j]=s[j];
    name[n]='.'; name[n+1]='D'; name[n+2]='4'; name[n+3]='P'; name[n+4]=0;
    return PRESENT(name);
}
int wy_scan(unsigned *m) {
    // A click during the short boot scan can yield to the file task.
    volatile unsigned *s=WX_STATE();
    if(s) for(unsigned i=0;i<40 && s[WORK]==1 && s[SCANNING];i++)
        API->tk_dly_tsk(10);
    return WX_PARSE(m);
}
#include "wz.inc"
int wy_picker(unsigned *m) {
    drop_held(WX_STATE());
    int rc=wy_scan(m);
    if(rc<=0 || m[0]>128) return 0;
    // OFF, LOG and 1D presets alone must not capture Picture Control.
    for(unsigned i=11;i<m[0];i++) {
        unsigned *r=m+64+i*5;
        if(r[2]==6 && ((const char *)r[1])[0] &&
           ((int (*)(const char *,const char *))0x11e196bf)( (const char *)r[1],"OFF")==0) {
            volatile unsigned *s=WX_STATE();
            if(s && s[DIRECT]) { s[COUNT]=rc; sync_wy(); s[HELD]=(unsigned)m; }
            return rc;
        }
    }
    return 0;
}
int wy_restore(volatile unsigned *s,void *r,unsigned mode,unsigned save) {
    int rc=((int (*)(volatile unsigned *,void *,unsigned,unsigned))0x11e1b289)(s,r,mode,save);
    if(rc && !save) s[RESTORED]=0;
    return rc;
}
static void boot_task(int code,void *context) {
    (void)code;(void)context;
    volatile unsigned *s=WX_STATE();
    if(s) {
        for(unsigned i=0;i<7;i++) {
            API->tk_dly_tsk(i?240:80);
            if(RUN || s[RESTORED]) break;
            if(s[SCANNING] || MOVIE!=1 || API->settings_get(0x158e)!=1) continue;
            if(!PRESENT("ZCLRA.CFG") && !PRESENT("ZCLRB.CFG") && !PRESENT("MOD02.Z50") && !PRESENT("MOD10.Z50")) continue;
            if(!PRESENT("DIRECT4.ON")) continue;
            unsigned *m=API->malloc(MENU_BYTES,0);
            if(!m) break;
            if(!RUN && !s[SCANNING] && !s[RESTORED] && MOVIE==1)
                WX_PARSE(m);
            API->free(m);
            if(s[RESTORED] || (s[DIRECT] && !PRESENT("ZCLRA.CFG") && !PRESENT("ZCLRB.CFG"))) break;
        }
        for(unsigned j=0;j<6 && s[EFFECT] && !s[TOUCHED] && !RUN && MOVIE==1;j++) {
            API->tk_dly_tsk(100);
            if(RUN || s[SCANNING]) break;
            refresh(s);
        }
        sync_wy(); s[WORK]=2;
    }
    API->tk_exd_tsk();
}
__attribute__((used,noinline)) void wy_start(void) {
    if(MOVIE!=1 || RUN) return;
    volatile unsigned *s=WX_RESERVE();
    if(!s || s[WORK] || s[RESTORED] || s[SCANNING]) return;
    unsigned t[14]; API->bzero(t,sizeof t);
    t[1]=0x41; t[2]=(unsigned)boot_task; t[3]=0x26;
    t[4]=0x4000; t[12]=0x554c5957; t[13]=0x54; // WYLUT
    s[WORK]=1; sync_wy();
    int id=API->tk_cre_tsk(t);
    if(id>0) {
        if(API->tk_sta_tsk(id,0)>=0) return;
        ((int (*)(int))0x10036048u)(id);
    }
    s[WORK]=0;
}
// Two consecutive Thumb BL instructions at each site. Preserve arguments
// across scheduling and tail-call the second routine with its original LR.
#define ENTER(fn,a,b,next) __attribute__((naked)) void fn(void) { \
    __asm__ volatile("ldr ip, =" #a "\n blx ip\n push {r0-r3}\n bl wy_start\n" \
        "pop {r0-r3}\n ldr lr, =" #next "\n ldr pc, =" #b "\n .ltorg\n"); }
ENTER(wy_lv,0x1040d311,0x102f0bf5,0x102f3f8d)
ENTER(wy_ready,0x10374575,0x10355eb3,0x102f2585)

