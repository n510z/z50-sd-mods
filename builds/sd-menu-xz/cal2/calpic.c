// SPDX-License-Identifier: GPL-3.0-or-later
// Nikon Z50 C2.60 XZ. Runs only from an explicit APPS selection in photo mode.
#include "z50_text.h"
typedef volatile unsigned vu;
typedef struct {const char *label,*arg; unsigned op,value,owner;} Row;
#define REG32(a) (*(vu *)(a))
#define MODE REG32(0xc24df5f4)
#define REC (*(volatile uint8_t*)0xc18c0609)
#define PARSE ((int (*)(void*))0x11e13b99)
#define STATE ((vu *(*)(void))0x11e19671)
#define APPLY ((int (*)(vu*,Row*,unsigned,unsigned))0x11e1b289)
#define REFRESH ((void (*)(vu *))0x11e1e7d5)
#define DISPATCH ((void (*)(const void*))0x101acc7b)
#define LIMIT 18
static Row stills[18]={{"OFF","OFF",6,0,2},{"SUNSET","CP01.Z3D",6,0,2},{"ARCTIC","CP02.Z3D",6,0,2},{"FLAT 10 SDR","CP03.Z3D",6,0,2},{"FLAT 12 SDR","CP04.Z3D",6,0,2},{"CINE SDR","CP05.Z3D",6,0,2},{"WARM SDR","CP06.Z3D",6,0,2},{"INFRARED VIBES","CP07.Z3D",6,0,2},{"NORDIC PORTRAIT","CP08.Z3D",6,0,2},{"AMBER DUSK","CP09.Z3D",6,0,2},{"SILVER MONO","CP10.Z3D",6,0,2},{"SEA GLASS","CP11.Z3D",6,0,2},{"AEROCHROME","CP12.Z3D",6,0,2},{"LOMO PURPLE","CP13.Z3D",6,0,2},{"CINESTILL 800T","CP14.Z3D",6,0,2},{"PORTRA 400","CP15.Z3D",6,0,2},{"KODAK 2383","CP16.Z3D",6,0,2},{"ALEXA 709","CP17.Z3D",6,0,2}};
static Row standard[18]={{"OFF","OFF",6,0,2},{"SUNSET","ZC01.Z3D",6,0,2},{"ARCTIC","ZC02.Z3D",6,0,2},{"FLAT 10 SDR","ZC03.Z3D",6,0,2},{"FLAT 12 SDR","ZC04.Z3D",6,0,2},{"CINE SDR","ZC05.Z3D",6,0,2},{"WARM SDR","ZC06.Z3D",6,0,2},{"INFRARED VIBES","ZC07.Z3D",6,0,2},{"NORDIC PORTRAIT","ZC08.Z3D",6,0,2},{"AMBER DUSK","ZC09.Z3D",6,0,2},{"SILVER MONO","ZC10.Z3D",6,0,2},{"SEA GLASS","ZC11.Z3D",6,0,2},{"AEROCHROME","ZC12.Z3D",6,0,2},{"LOMO PURPLE","ZC13.Z3D",6,0,2},{"CINESTILL 800T","ZC14.Z3D",6,0,2},{"PORTRA 400","ZC15.Z3D",6,0,2},{"KODAK 2383","ZC16.Z3D",6,0,2},{"ALEXA 709","ZC17.Z3D",6,0,2}};
static Row movie[18]={{"OFF","OFF",6,0,2},{"SUNSET","CV01.Z3D",6,0,2},{"ARCTIC","CV02.Z3D",6,0,2},{"FLAT 10 SDR","CV03.Z3D",6,0,2},{"FLAT 12 SDR","CV04.Z3D",6,0,2},{"CINE SDR","CV05.Z3D",6,0,2},{"WARM SDR","CV06.Z3D",6,0,2},{"INFRARED VIBES","CV07.Z3D",6,0,2},{"NORDIC PORTRAIT","CV08.Z3D",6,0,2},{"AMBER DUSK","CV09.Z3D",6,0,2},{"SILVER MONO","CV10.Z3D",6,0,2},{"SEA GLASS","CV11.Z3D",6,0,2},{"AEROCHROME","CV12.Z3D",6,0,2},{"LOMO PURPLE","CV13.Z3D",6,0,2},{"CINESTILL 800T","CV14.Z3D",6,0,2},{"PORTRA 400","CV15.Z3D",6,0,2},{"KODAK 2383","CV16.Z3D",6,0,2},{"ALEXA 709","CV17.Z3D",6,0,2}};
static const app_api_t *a;
static vu *s;
static char logbuf[4096], latest[13];
static unsigned used, count, highest, manual, log_ready;
static char path[]="A:\\LUT00000.TXT";
static void message(const char *,const char *,unsigned);
static int new_log(void){
    for(unsigned i=1;i<=999;i++){
        path[8]='0'+i/100;path[9]='0'+(i/10)%10;path[10]='0'+i%10;
        z50_file_t f;
        if(!z50_open_read(a,&f,path)){log_ready=1;return 1;}
        a->file_close(&f);
    }
    return 0;
}
static const char *stage="CHECK";
static int eq(const char *p,const char *q) {
    if(!p || !q)return 0;
    while(*p && *p==*q){p++;q++;}
    return *p==*q;
}
static void append(const char *p){
    while(*p && used+1<sizeof logbuf) logbuf[used++]=*p++;
}
static int line(const char *p){
    append(p); append("\r\n");
    if(!log_ready && !new_log())return 0;
    return z50_save(a,path,logbuf,used);
}
static void number(unsigned n){
    char tmp[11];unsigned i=0;
    do{tmp[i++]='0'+n%10;n/=10;}while(n);
    while(i && used+1<sizeof logbuf)logbuf[used++]=tmp[--i];
}
static int photo(void){return !MODE && !REC && !a->settings_get(0x158e);}
static int stop(void){
    return *a->stop_request || !photo() ||
        (z50_keys(a)&(Z50_MENU|Z50_REC|(manual?0u:(Z50_SHUTTER_FULL|Z50_SHUTTER_HALF))));
}
static int delay(unsigned ms){
    while(ms){
        if(stop())return 0;
        unsigned n=ms<25?ms:25;
        a->tk_dly_tsk(n);ms-=n;
    }
    return !stop();
}
// Family 2 copies all 48 bytes synchronously. Keep the actual keys intact.
static void key(unsigned mask){
    unsigned words[12],msg[2]={0,(unsigned)words};
    for(unsigned i=0;i<12;i++)words[i]=a->buttons[i];
    words[0]|=mask;
    words[4]=words[5]=0;
    DISPATCH(msg);
}
static int32_t each(const uint8_t *e){
    if((e[0x20e]&0x10) || !*(const uint32_t*)(e+0x218))return 0;
    unsigned n=0;
    for(unsigned i=0;i<8;i++){
        if(!e[i])return 0;
        if(i<4) continue;
        if(e[i]<'0' || e[i]>'9')return 0;
        n=n*10+(e[i]-'0');
    }
    if(!eq((const char*)e+8,".JPG") && !eq((const char*)e+8,".jpg"))return 0;
    count++;
    if(n>highest){
        highest=n;
        for(unsigned i=0;i<13;i++)latest[i]=e[i];
    }
    return 0;
}
static int scan(void){
    count=highest=0;latest[0]=0;
    return z50_list("A:\\DCIM\\100NZ_50\\",each)==Z50_LIST_END;
}
static int matches(Row *r){
    // Bit 6 is LOG VIEW ASSIST (DEVELOPED), independent of the profile.
    // Ignore only that bit for identity. Keep trial/invalid flags and
    // compare the complete state, including view assist, for ISP readiness.
    unsigned e=s[0x1350/4]&~0x40u;
    if(s[0x1354/4])return 0;
    if(!e)return eq(r->arg,"OFF");
    if(e==24 || e==32)
        return r->op==6 && eq((const char*)s+0xa78,r->arg) && e==s[0x1024/4]*8;
    return eq(r->arg,e==5?"LOG10.NKC":e==6?"LOG12.NKC":
        e==1?"CINE.NKC":e==2?"WARM.NKC":"");
}
static int ready(Row *r,unsigned epoch){
    return matches(r) && s[0x133c/4]==epoch && s[0x136c/4]==s[0x1350/4]
        && !s[0x1370/4] && s[0x1338/4] && !s[0xb04/4];
}
static const char *run(Row **set){
    if(!scan())return "STOP DCIM 100NZ_50";
    unsigned prev=count,seq=highest;
    append("BASE ");if(!line(latest[0]?latest:"NO JPEG LISTED"))return "STOP LOG";
    if(seq>9999-LIMIT)return "STOP FOLDER END";
    if(!delay(450))return "CANCEL";
    for(unsigned t=0;t<40 && (z50_keys(a)&Z50_OK);t++)if(!delay(50))return "CANCEL";
    if(z50_keys(a)&Z50_OK)return "STOP OK HELD";
    // Leave setup without actuating the shutter.
    key(0x80000000); int go=delay(250); key(0);
    if(!go || !delay(1500))return "CANCEL";
    for(unsigned i=0;i<LIMIT;i++){
        Row *r=set[i];
        stage=r->label;
        if(stop())return "CANCEL";
        if(!scan() || count!=prev || highest!=seq)return "STOP DCIM CHANGED";
        if(stop())return "CANCEL";
        if(APPLY(s,r,0,0) || !matches(r))return "STOP PROFILE";
        unsigned epoch=s[0x133c/4];
        for(unsigned n=0;n<20;n++){
            if(!delay(50))return "CANCEL";
            if(!matches(r) || s[0x133c/4]!=epoch)return "STOP CHANGED";
            REFRESH(s);
            if(ready(r,epoch))break;
        }
        if(!ready(r,epoch))return "STOP ISP";
        if(!delay(450))return "CANCEL";
        if(manual){
            // A timed-out auto attempt disables synthetic presses for the
            // rest of this run. Only a new file can move to the next row.
            static char prompt[]="PRESS SHUTTER 00/18";
            prompt[14]='0'+(i+1)/10;
            prompt[15]='0'+(i+1)%10;
            if(!scan())return "STOP CARD";
            if(count==prev && highest==seq){
                if(!ready(r,epoch))return "STOP BEFORE MANUAL";
                message(prompt,r->label,1500);
                for(unsigned n=0;n<120;n++){
                    if(!delay(250))return "CANCEL";
                    if(!scan())return "STOP CARD";
                    if(count!=prev || highest!=seq)break;
                    if(!matches(r) || s[0x133c/4]!=epoch)return "STOP CHANGED";
                }
            }
            if(count==prev && highest==seq)return "STOP NO NEW JPEG";
            for(unsigned n=0;n<100 && (z50_keys(a)&(Z50_SHUTTER_HALF|Z50_SHUTTER_FULL));n++){
                if(!delay(50))return "CANCEL";
            }
            if(z50_keys(a)&(Z50_SHUTTER_HALF|Z50_SHUTTER_FULL))return "RELEASE SHUTTER";
        }
        if(count!=prev+1 || highest<=seq)return "STOP EXTRA FILE";
        if(!matches(r) || s[0x133c/4]!=epoch)return "STOP CHANGED";
        prev=count;seq=highest;
        append(latest);append("  ");append(r->arg);append("  ");
        append(r->label);append("  MS ");number(z50_ms());
        append(" FX ");number(s[0x1350/4]);append(" EPOCH ");number(epoch);
        vu *d=(vu*)s[0x1334/4];
        if(d){append(" MASK ");number(d[0x66c/4]);append(" SEEN ");number(d[0x664/4]);}
        if(!line(""))return "STOP LOG";
        if(!delay(450))return "CANCEL";
    }
    return "DONE 18";
}

// Only draw on the existing overlay while the UI is paused. No shooting,
// file I/O or profile changes while the Nikon UI tasks are suspended.
static void message(const char *title,const char *detail,unsigned duration){
    if(REC || *a->stop_request)return;
    int32_t ids[UI_TASK_COUNT];
    z50_osd_save_t k;k.copy=0;
    ui_suspend(ids);
    if(z50_osd(a,&k.s) && k.s.w==720 && k.s.h==480){
        z50_osd_save(a,&k);
        if(k.copy){
            unsigned bg=z50_yuv_pair(16,27,41),fg=z50_yuv_pair(246,249,250);
            text_line(&k.s,1,5,"CAL PHOTO   /   18 JPEG",28,z50_yuv_pair(241,191,69),bg);
            text_line(&k.s,1,6,title,28,fg,bg);
            text_line(&k.s,1,7,detail,28,fg,bg);
            for(unsigned y=160;y<256;y++)
                for(unsigned x=24;x<696;x++) k.s.alpha[y*k.s.alpha_stride+x]=255;
            z50_osd_flush(a,&k.s);
            for(unsigned t=0;t<duration && !*a->stop_request;t+=50){
                if(REC || (z50_keys(a)&(Z50_SHUTTER_FULL|Z50_SHUTTER_HALF|Z50_MENU)))break;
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
int32_t lut_main(const app_api_t *api,uint32_t argc,const char *arg){
    (void)argc;(void)arg;
    if((unsigned)api!=0x11e17aac)return -1;
    a=api;
    unsigned build=REG32(0x11e1fb9c);
    if(build!=0x32205a58u){
        // XX and XY expose the same file API. Identify an older install
        // without ever calling the XZ colour routines on that install.
        const char *why="CHECK FIRMWARE VERSION";
        if(build==0x32205858u || build==0x32205958u){
            why=build==0x32205858u?"ACTIVE XX / INSTALL XZ":"ACTIVE XY / INSTALL XZ";
            if(photo() && !*a->stop_request && REG32(0x11e17ae8)==0x11e12b9du)
                line(why);
        }
        message("XZ FIRMWARE REQUIRED",why,3000);
        return -1;
    }
    if(!photo() || *a->stop_request){
        if(!REC && !*a->stop_request)line("XZ / SET DIAL TO PHOTO");
        message("SET DIAL TO PHOTO","THEN OPEN CAL PHOTO",2400);
        return -2;
    }
    unsigned *m=0;
    Row *set[LIMIT],*orig=0;
    set[0]=0;
    manual=1;
    int rc=-4;
    const char *result="CHECK CARD";
    if(!line("XZ / CAL PHOTO / ZC2 / 100NZ_50 / MENU = STOP")){
        message("CANNOT WRITE TEST LOG","CHECK SD AND MODS/LOGS",3000);
        return -3;
    }
    if(!(m=a->malloc(0x34ec,0))){result="NOT ENOUGH MEMORY";goto done;}
    if(PARSE(m)<=0 || m[0]>128){result="CHECK MODS/MENU";goto done;}
    if(!(s=STATE()) || !s[0x1338/4]){result="CHECK DIRECT4.ON";goto done;}
    for(unsigned i=11;i<m[0];i++){
        Row *r=(Row*)(m+64+5*i);
        if((r->op==6 || r->op==2 || r->op==3) && matches(r))orig=r;
    }
    for(unsigned i=0;i<LIMIT;i++){
        if(matches(&stills[i]))orig=&stills[i];
        if(matches(&movie[i]))orig=&movie[i];
        set[i]=&standard[i];
    }
    if(!orig){result="SELECT OFF FIRST";goto done;}
    if(stop()){result="CANCEL BEFORE START";goto done;}
    append("START ");if(!line(orig->arg)){result="STOP LOG";goto done;}
    message("18 JPEG / MANUAL SHUTTER","WAIT FOR EACH PROMPT",1100);
    if(stop()){result="CANCEL BEFORE START";goto done;}
    stage="LEAVE MENU";
    result=run(set);
    rc=eq(result,"DONE 18")?0:-5;
    append("STEP ");append(stage);append("\r\n");
    append(result);append("\r\n");
    if(!REC && MODE<=1 && !APPLY(s,orig,MODE,0) && matches(orig)){
        append("RESTORED ");
        if(!line(orig->arg)){result="LOG WRITE FAILED";rc=-6;}
    }else{
        result="RESTORE FAILED - RESTART";line(result);rc=-6;
    }
done:
    if(rc==-4)line(result);
    if(m)a->free(m);
    message(result,rc?stage:"SAVED / PROFILE RESTORED",rc?3000:1800);
    return rc;
}

