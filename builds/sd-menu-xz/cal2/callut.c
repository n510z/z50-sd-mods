// SPDX-License-Identifier: GPL-3.0-or-later
#include "common.h"
#define APPLY ((int (*)(vu*,Row*,unsigned,unsigned))0x11e1b289)
static unsigned mode;
static int safe(void){
    return MODE==mode && !REC && !PREP && !*a->stop_request;
}
static void file(char *name,unsigned i){
    name[0]='Z';name[1]='C';
    name[2]='0'+i/10;
    name[3]='0'+i%10;
}
static int same(z50_osd_t *srf){
    z50_osd_t o;
    return z50_osd(a,&o) && o.color==srf->color && o.alpha==srf->alpha &&
        srf->w==o.w && srf->h==o.h && srf->color_stride==o.color_stride && srf->alpha_stride==o.alpha_stride;
}
static void draw(z50_osd_t *o,unsigned selected,unsigned active){
    unsigned dark=z50_yuv_pair(16,24,35),white=z50_yuv_pair(245,246,250);
    unsigned hi=mode?z50_yuv_pair(255,187,57):z50_yuv_pair(71,224,186);
    unsigned page=selected/6;
    static char head[]="CAL LUTS   PHOTO        1/3";
    if(mode){
        const char *v="VIDEO";
        for(unsigned i=0;i<5;i++)head[11+i]=v[i];
    }
    head[24]='1'+page;
    text_line(o,1,1,head,28,hi,dark);
    text_line(o,1,2,"----------------------------",28,hi,dark);
    for(unsigned j=0;j<6;j++){
        unsigned idx=j+page*6,fg=selected==idx?dark:white,bg=selected==idx?hi:dark;
        static char id[]="  00 ";
        id[0]=idx==active?'*':' ';
        id[2]='0'+idx/10;id[3]='0'+idx%10;
        text_line(o,1,3+j,id,5,fg,bg);
        text_line(o,6,3+j,names[idx],23,fg,bg);
    }
    text_line(o,1,9,"< > PAGE   OK SET   MENU X",28,hi,dark);
    for(unsigned y=32;y<320;y++)for(unsigned x=24;x<696;x++)o->alpha[y*o->alpha_stride+x]=255;
    z50_osd_flush(a,o);
}
static int choose(unsigned active){
    int32_t ids[UI_TASK_COUNT];
    z50_osd_save_t k;k.copy=0;
    int result=-1;
    ui_suspend(ids);
    if(safe() && z50_osd(a,&k.s) && k.s.w==720 && k.s.h>=320){
        z50_osd_save(a,&k);
        if(k.copy){
            unsigned n=active<18?active:0,prev=~0u,last=z50_ms();
            draw(&k.s,n,active);
            while(safe() && z50_ms()-last<60000){
                a->tk_dly_tsk(35);
                if(!safe() || !same(&k.s))break;
                unsigned keys=z50_keys(a);
                if(keys&(Z50_MENU|Z50_SHUTTER_HALF|Z50_SHUTTER_FULL|Z50_REC))break;
                unsigned fresh=keys&~prev;prev=keys;
                if(!fresh)continue;
                last=z50_ms();
                if(fresh&Z50_OK){result=(int)n;break;}
                if(fresh&Z50_DOWN)n=(n+1)%18;
                else if(fresh&Z50_UP)n=(n+17)%18;
                else if(fresh&Z50_RIGHT)n=(n+6)%18;
                else if(fresh&Z50_LEFT)n=(n+12)%18;
                else continue;
                draw(&k.s,n,active);
            }
            for(unsigned i=0;i<15 && safe() && (z50_keys(a)&(Z50_OK|Z50_MENU));i++)a->tk_dly_tsk(20);
            if(same(&k.s))z50_osd_restore(a,&k);else a->free(k.copy);
        }
    }
    ui_resume(ids);
    return result;
}
int32_t cal_main(const app_api_t *api,uint32_t argc,const char *arg){
    (void)argc;(void)arg;
    if((unsigned)api!=0x11e17aac || REG32(0x11e1fb9c)!=0x32205a58u)return -1;
    a=api;mode=MODE;
    if(mode>1 || !safe() || a->settings_get(0x158e)!=mode)return -2;
    unsigned *m=a->malloc(0x34ec,0);
    if(!m)return -3;
    int good=PARSE(m)>0;
    a->free(m);
    if(!good || !(s=STATE()) || !s[0x1338/4] || !s[0x1334/4]){
        message("CHECK DIRECT4.ON","CAL LUTS",2000);return -4;
    }
    unsigned fx=s[0x1350/4]&~64u,active=fx?99:0;
    if(!safe() || s[0xb04/4] || (fx&128u))return -5;
    static char path[]="CP00.Z3D";
    if(fx==24 || fx==32)for(unsigned i=1;i<18;i++){
        file(path,i);
        if(eq(path,(const char*)s+0xa78))active=i;
    }
    int selected=choose(active);
    if(selected<0 || !safe())return 0;
    file(path,selected);
    Row row={names[selected],selected?path:"OFF",6,0,2};
    if(a->settings_get(0x158e)!=mode || !safe() || s[0xb04/4])return -6;
    // The XZ parser stages and checks the pair before publishing it.
    // Session only. Leave saved user settings and original LUTs untouched.
    if(APPLY(s,&row,mode,0)){
        message("CHECK LUT PAIR",row.arg,2200);return -7;
    }
    unsigned epoch=s[0x133c/4];
    for(unsigned i=0;i<16 && safe() && epoch==s[0x133c/4];i++){
        if(i)a->tk_dly_tsk(30);
        if(!safe() || epoch!=s[0x133c/4])break;
        if(!s[0x1370/4] && s[0x136c/4]==s[0x1350/4])break;
        REFRESH(s);
    }
    fx=s[0x1350/4]&~64u;
    if(!safe())return 0;
    if(s[0x1354/4] || epoch!=s[0x133c/4] || (selected?
        ((fx!=24 && fx!=32) || !eq((const char*)s+0xa78,path)):fx!=0)){
        message("PROFILE NOT SET",row.arg,2000);return -8;
    }
    message(mode?"VIDEO / SELECTED":"PHOTO / SELECTED",row.label,1200);
    return 0;
}

