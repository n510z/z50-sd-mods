// SPDX-License-Identifier: GPL-3.0-or-later
// Nikon Z50 C2.60 XZ. Temporary XZ profile picker, no CFG writes.
#include "z50_text.h"
typedef volatile unsigned vu;
typedef struct {const char *label,*arg; unsigned op,value,owner;} Row;
#define REG32(a) (*(vu *)(a))
#define MODE REG32(0xc24df5f4)
#define PREP (*(volatile uint8_t*)0xc18c0609)
#define REC REG32(0xc1816a40)
#define ERROR_CODE REG32(0xc24dfb0c)
#define PARSE ((int (*)(void*))0x11e13b99)
#define STATE ((vu *(*)(void))0x11e19671)
#define VALID ((int (*)(unsigned))0x11e1e769)
#define REFRESH ((void (*)(vu *))0x11e1e7d5)
#define DISPATCH ((void (*)(const void*))0x101acc7b)
#define LIMIT 18
static const app_api_t *a;
static vu *s;
static int eq(const char *p,const char *q) {
    if(!p || !q)return 0;
    while(*p && *p==*q){p++;q++;}
    return *p==*q;
}
// Only draw on the existing overlay while the UI is paused. No shooting,
// file I/O or profile changes while the Nikon UI tasks are suspended.
static void message(const char *title,const char *detail,unsigned duration){
    if(REC || PREP || *a->stop_request)return;
    int32_t ids[UI_TASK_COUNT];
    z50_osd_save_t k;k.copy=0;
    ui_suspend(ids);
    if(z50_osd(a,&k.s) && k.s.w==720 && k.s.h>=320){
        z50_osd_save(a,&k);
        if(k.copy){
            unsigned bg=z50_yuv_pair(16,27,41),fg=z50_yuv_pair(246,249,250);
            text_line(&k.s,1,5,"Z50   /   CAL LUTS",28,z50_yuv_pair(241,191,69),bg);
            text_line(&k.s,1,6,title,28,fg,bg);
            text_line(&k.s,1,7,detail,28,fg,bg);
            for(unsigned y=160;y<256;y++)
                for(unsigned x=24;x<696;x++) k.s.alpha[y*k.s.alpha_stride+x]=255;
            z50_osd_flush(a,&k.s);
            for(unsigned t=0;t<duration && !*a->stop_request;t+=50){
                if(REC || PREP || (z50_keys(a)&(Z50_SHUTTER_FULL|Z50_SHUTTER_HALF|Z50_MENU)))break;
                a->tk_dly_tsk(50);
            }
            z50_osd_t now;
            if(z50_osd(a,&now) && now.color==k.s.color && now.alpha==k.s.alpha &&
               now.w==k.s.w && now.h==k.s.h && now.color_stride==k.s.color_stride &&
               now.alpha_stride==k.s.alpha_stride) z50_osd_restore(a,&k);
            else a->free(k.copy);
        }
    }
    ui_resume(ids);
}

static const char *const names[18]={"OFF","SUNSET","ARCTIC","FLAT 10 SDR","FLAT 12 SDR","CINE SDR","WARM SDR","INFRARED VIBES","NORDIC PORTRAIT","AMBER DUSK","SILVER MONO","SEA GLASS","AEROCHROME","LOMO PURPLE","CINESTILL 800T","PORTRA 400","KODAK 2383","ALEXA 709"};
