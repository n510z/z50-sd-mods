// SPDX-License-Identifier: GPL-3.0-or-later
// Nikon Z50 C2.60 XZ. Runs only from an explicit APPS selection in photo mode.
#include "z50.h"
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
static const app_api_t *a;
static vu *s;
static char logbuf[2048], latest[13];
static unsigned used, count, highest;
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
    return z50_save(a,"A:\\LUTTEST.TXT",logbuf,used);
}
static int photo(void){return !MODE && !REC && !a->settings_get(0x158e);}
static int stop(void){
    return *a->stop_request || !photo() ||
        (z50_keys(a)&(Z50_MENU|Z50_SHUTTER_FULL|Z50_SHUTTER_HALF|Z50_REC));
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
    count=highest=0;
    return z50_list("A:\\DCIM\\100NZ_50\\",each)==Z50_LIST_END;
}
static int matches(Row *r){
    unsigned e=s[0x1350/4];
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
    if(seq>9999-LIMIT)return "STOP FOLDER END";
    if(!delay(450))return "CANCEL";
    for(unsigned t=0;t<40 && (z50_keys(a)&Z50_OK);t++)if(!delay(50))return "CANCEL";
    if(z50_keys(a)&Z50_OK)return "STOP OK HELD";
    // Leave setup without actuating the shutter.
    key(0x80000000); int go=delay(180); key(0);
    if(!go || !delay(750))return "CANCEL";
    for(unsigned i=0;i<LIMIT;i++){
        Row *r=set[i];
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
        key(0x80000000);go=delay(350);
        if(!go || !ready(r,epoch)){key(0);return "STOP BEFORE SHOT";}
        key(0xc0000000);go=delay(65);key(0);
        if(!go)return "CANCEL DURING SHOT";
        for(unsigned n=0;n<32;n++){
            if(!delay(250))return "CANCEL";
            if(!scan())return "STOP CARD";
            if(count==prev)continue;
            if(count!=prev+1 || highest<=seq)return "STOP EXTRA FILE";
            break;
        }
        if(count!=prev+1)return "STOP NO NEW JPEG";
        prev=count;seq=highest;
        append(latest);append("  ");append(r->arg);append("  ");
        if(!line(r->label))return "STOP LOG";
        if(!delay(450))return "CANCEL";
    }
    return "DONE 18";
}
int32_t lut_main(const app_api_t *api,uint32_t argc,const char *arg){
    (void)argc;(void)arg;
    if(REG32(0x11e1fb9c)!=0x32205a58u || (unsigned)api!=0x11e17aac)return -1;
    a=api;
    if(!photo() || *a->stop_request)return -2;
    unsigned *m=a->malloc(0x34ec,0);
    if(!m)return -3;
    Row *set[LIMIT],*orig=0;set[0]=0;
    unsigned k=1,apps=0;
    int rc=-4;
    if(PARSE(m)<=0 || m[0]>128 || !(s=STATE()) || !s[0x1338/4])goto done;
    for(unsigned i=11;i<m[0];i++){
        Row *r=(Row*)(m+64+5*i);
        if(r->op==5 && r->owner==3)apps++;
        if(r->op!=6 && r->op!=3 && r->op!=2)continue;
        if(matches(r))orig=r;
        if(eq(r->arg,"OFF"))set[0]=r;
        else if(k<LIMIT)set[k++]=r;
        else goto done;
    }
    if(!orig || !set[0] || k!=LIMIT || apps<2 || stop())goto done;
    if(!line("XZ / PHOTO / 100NZ_50 / MENU = STOP"))goto done;
    append("START ");if(!line(orig->arg))goto done;
    const char *result=run(set);
    rc=eq(result,"DONE 18")?0:-5;
    append(result); append("\r\n");
    // Never write the persistent colour journal. Avoid touching REC.
    if(!REC && MODE<=1 && !APPLY(s,orig,MODE,0) && matches(orig)){
        append("RESTORED ");line(orig->arg);
    } else {line("RESTORE FAILED - RESTART");rc=-6;}
done:
    a->free(m);
    return rc;
}


