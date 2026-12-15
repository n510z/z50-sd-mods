// SPDX-License-Identifier: GPL-3.0-or-later
// Nikon Z50 C2.60 XZ. Runs only from an explicit APPS selection in movie mode.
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
static Row stills[18]={{"OFF","OFF",6,0,2},{"SUNSET","CP01.Z3D",6,0,2},{"ARCTIC","CP02.Z3D",6,0,2},{"FLAT 10 SDR","CP03.Z3D",6,0,2},{"FLAT 12 SDR","CP04.Z3D",6,0,2},{"CINE SDR","CP05.Z3D",6,0,2},{"WARM SDR","CP06.Z3D",6,0,2},{"INFRARED VIBES","CP07.Z3D",6,0,2},{"NORDIC PORTRAIT","CP08.Z3D",6,0,2},{"AMBER DUSK","CP09.Z3D",6,0,2},{"SILVER MONO","CP10.Z3D",6,0,2},{"SEA GLASS","CP11.Z3D",6,0,2},{"AEROCHROME","CP12.Z3D",6,0,2},{"LOMO PURPLE","CP13.Z3D",6,0,2},{"CINESTILL 800T","CP14.Z3D",6,0,2},{"PORTRA 400","CP15.Z3D",6,0,2},{"KODAK 2383","CP16.Z3D",6,0,2},{"ALEXA 709","CP17.Z3D",6,0,2}};
static Row standard[18]={{"OFF","OFF",6,0,2},{"SUNSET","ZC01.Z3D",6,0,2},{"ARCTIC","ZC02.Z3D",6,0,2},{"FLAT 10 SDR","ZC03.Z3D",6,0,2},{"FLAT 12 SDR","ZC04.Z3D",6,0,2},{"CINE SDR","ZC05.Z3D",6,0,2},{"WARM SDR","ZC06.Z3D",6,0,2},{"INFRARED VIBES","ZC07.Z3D",6,0,2},{"NORDIC PORTRAIT","ZC08.Z3D",6,0,2},{"AMBER DUSK","ZC09.Z3D",6,0,2},{"SILVER MONO","ZC10.Z3D",6,0,2},{"SEA GLASS","ZC11.Z3D",6,0,2},{"AEROCHROME","ZC12.Z3D",6,0,2},{"LOMO PURPLE","ZC13.Z3D",6,0,2},{"CINESTILL 800T","ZC14.Z3D",6,0,2},{"PORTRA 400","ZC15.Z3D",6,0,2},{"KODAK 2383","ZC16.Z3D",6,0,2},{"ALEXA 709","ZC17.Z3D",6,0,2}};
static Row movie[18]={{"OFF","OFF",6,0,2},{"SUNSET","CV01.Z3D",6,0,2},{"ARCTIC","CV02.Z3D",6,0,2},{"FLAT 10 SDR","CV03.Z3D",6,0,2},{"FLAT 12 SDR","CV04.Z3D",6,0,2},{"CINE SDR","CV05.Z3D",6,0,2},{"WARM SDR","CV06.Z3D",6,0,2},{"INFRARED VIBES","CV07.Z3D",6,0,2},{"NORDIC PORTRAIT","CV08.Z3D",6,0,2},{"AMBER DUSK","CV09.Z3D",6,0,2},{"SILVER MONO","CV10.Z3D",6,0,2},{"SEA GLASS","CV11.Z3D",6,0,2},{"AEROCHROME","CV12.Z3D",6,0,2},{"LOMO PURPLE","CV13.Z3D",6,0,2},{"CINESTILL 800T","CV14.Z3D",6,0,2},{"PORTRA 400","CV15.Z3D",6,0,2},{"KODAK 2383","CV16.Z3D",6,0,2},{"ALEXA 709","CV17.Z3D",6,0,2}};
static const app_api_t *a;
static vu *s;
static char logbuf[12288];
static unsigned used, log_ready;
static char path[]="A:\\VID00000.TXT";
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
// Family 2 copies all 48 bytes synchronously. Keep the actual keys intact.
static void key(unsigned mask){
    unsigned words[12],msg[2]={0,(unsigned)words};
    for(unsigned i=0;i<12;i++)words[i]=a->buttons[i];
    words[0]|=mask;
    words[4]=words[5]=0;
    DISPATCH(msg);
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
            text_line(&k.s,1,5,"CAL VIDEO   /   1 CLIP",28,z50_yuv_pair(241,191,69),bg);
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
// The XZ parser checks both the source and its D4P companion. Only the
// compiled bank is needed after staging. Never persist a test selection.
#define STAGE ((int (*)(vu*,Row*,unsigned))0x11e1aa75)
#define DROP ((void (*)(vu*))0x11e19b9d)
#define PUBLISH ((void (*)(vu*))0x11e1ee25)
#define PASS ((unsigned (*)(unsigned,unsigned*,unsigned,unsigned))0x11e1bcb9)
#define TOKEN 0x11e1f40cu
#define FX s[0x1350/4]
#define EPOCH s[0x133c/4]
#define HANDLE d[0x660/4]
#define SEEN d[0x664/4]
#define TONES d[0x2690/4]
#define MS 3000u
typedef struct { unsigned kind, words[313]; } Bank;
static Bank cache[LIMIT],original;
static Row *rows[LIMIT],*orig;
static vu *d;
static unsigned epoch,fx,start,initial,changed;
static void number(unsigned n){
    char tmp[11];unsigned i=0;
    do{tmp[i++]='0'+n%10;n/=10;}while(n);
    while(i) {if(used+1<sizeof logbuf)logbuf[used++]=tmp[--i];else break;}
}
static int available(void){
    return !*a->stop_request && MODE==1 && !(z50_keys(a)&Z50_MENU);
}
static int own(void){
    return FX==fx && EPOCH==epoch && s[0x1334/4]==(unsigned)d &&
        s[0x1338/4] && !s[0x1354/4] && !s[0xb04/4];
}
static int idle(void){
    return !s[0x1370/4] && !d[0x670/4] && !d[0x26ac/4];
}
static int active(unsigned h){
    return h>=0xc0000000u && h<0xd0000000u && !(h&3) && h==HANDLE &&
        (h==REG32(0xc180afc8) || h==REG32(0xc180afcc)) &&
        !*(volatile uint8_t*)(h+4) && MODE==1 && (REG32(0x20144110)&1);
}
static void *slot(vu *st,unsigned e){
    if(e>=24)return (void*)(st[0x1334/4]+(e==32?816:0));
    return (void*)(st+4+((e-1)&1)*313);
}
static int copy_bank(Bank *b,vu *t,Row *r){
    unsigned e=t[2]?t[2]:t[0x1024/4]*8;
    b->kind=e;
    if(!e)return eq(r->arg,"OFF");
    if(e==24 || e==32){
        if(!t[0x1334/4] || r->op!=6 || !eq((const char*)t+0xa78,r->arg))return 0;
        a->memcpy(b->words,slot(t,e),816);
        return b->words[0]==0x31503444;
    }
    if((e!=1 && e!=2 && e!=5 && e!=6) || (r->op!=2 && r->op!=3))return 0;
    a->memcpy(b->words,slot(t,e),1252);
    return 1;
}
static int preload(void){
    for(unsigned i=0;i<LIMIT;i++){
        Row *r=rows[i];stage=r->label;
        if(!available() || REC || PREP || !own())return 0;
        int err=0,ok=0;
        for(unsigned attempt=0;attempt<3;attempt++){
            if(attempt){
                a->tk_dly_tsk(80);
                if(!available() || REC || PREP || !own())return 0;
            }
            err=STAGE(s,r,1);
            vu *t=(vu*)s[0x134c/4];
            ok=!err && t && copy_bank(&cache[i],t,r);
            DROP(s);
            if(ok)break;
        }
        if(!ok){append("LOAD ");append(r->arg);append(" STATUS ");number(-err);append("\r\n");return 0;}
        a->tk_dly_tsk(5);
    }
    return 1;
}
// Keep the persistent name, allocations, log assist and config untouched.
// Publish only after filling an inactive resident bank. No app pointers escape.
static void publish(unsigned e){
    fx=e|(initial&64);
    __asm__ volatile("dmb ish":::"memory");
    FX=fx;
    epoch++;
    PUBLISH(s+0x400);
}
static unsigned apply(Bank *b,int restore){
    unsigned e=b->kind,old=fx&~64u;
    if(e){
        if(!restore){
            if(e>=24)e=old==24?32:24;
            else e=(e&4)+(old&1)+1;
        }
        a->memcpy(slot(s,e),b->words,e>=24?816:1252);
    }
    publish(e);
    return e;
}
// When XZ first loads after live view started, the six stock tone sources
// can be absent. Capture only ungraded OFF, only from a stable processor 0.
// PASS copies the originals into resident XZ storage.
static unsigned curves[6][103],ptrs[6],params[53];
static int seed(unsigned h,int recording){
    if(TONES==63)return 1;
    if(TONES || (fx&~64u) || !idle() || !active(h))return 0;
    for(unsigned i=0;i<6;i++){
        unsigned varied=0;
        for(unsigned j=0;j<103;j++){
            unsigned x=REG32(0x20383900+i*416+j*4);
            if(j==102)x&=65535;
            if(x&0xc000c000u)return 0;
            curves[i][j]=x;
            if(j && j<102 && x!=curves[i][0])varied++;
        }
        if(varied<8)return 0;
        ptrs[i]=(unsigned)curves[i];
    }
    if(!idle() || !active(h) || !own() || TONES || !available())return 0;
    if(recording){
        if(REC!=1 || ERROR_CODE || z50_ms()-start>=MS)return 0;
    }else if(REC || PREP)return 0;
    params[23]=(unsigned)ptrs;
    PASS(h,params,0,TOKEN);
    params[23]=0;
    return TONES==63;
}
// C2.60 movie P25 supplies RGB indices 1,3,5 (SEEN 0x1fffea).
// XZ natively handles this layout, including its own identity-ramp
// mirroring. Bit 24 is runtime mirror state, not another source.
// Require CMAT, both gains, all twelve HS rows and the whole movie
// RGB bank. Keep the existing six-tone check and reject partial data.
static int colour_sources(void){
    unsigned seen=SEEN&0x1fffffu;
    return seen==0x1fffeau || seen==0x1fffffu;
}
static int sources(void){
    return colour_sources() && TONES==63;
}
static void status(const char *tag){
    append(tag);append(" SEEN ");number(SEEN);append(" TONES ");number(TONES);
    append(" MASK ");number(d[0x66c/4]);append(" ACTIVE ");number(active(HANDLE));
    append(" IDLE ");number(idle());append(" PREP ");number(PREP);
    append(" REC ");number(REC);append(" FX ");number(FX);
    append(" ACK ");number(s[0x136c/4]);append(" APPLIED ");number(d[0x2694/4]);
    append(" EPOCH ");number(EPOCH);append("/");number(d[0x668/4]);
    append(" ERROR ");number(ERROR_CODE);append("\r\n");
}
static int applied(unsigned e){
    unsigned mask=e>=24?15:e?16:0;
    return own() && idle() && d[0x668/4]==epoch && d[0x2694/4]==fx &&
        s[0x136c/4]==fx && (!mask || (d[0x66c/4]&mask)==mask);
}
static int live(unsigned h){
    return REC==1 && !ERROR_CODE && available() && own() && idle() && active(h) && sources();
}
// The menu refresh skips PREP. Some sessions may keep that flag set
// throughout REC. Use the same XZ sparse colour writers only for a settled
// recording with all five source groups. Never initiate a stream/config.
#define GROUP(addr) ((void (*)(unsigned,unsigned))(addr))
static int recording_pass(unsigned h,unsigned e){
    if(!live(h) || !PREP || z50_ms()-start<MS)return 0;
    PASS(h,params,0,TOKEN);
    if(!live(h) || d[0x668/4]!=epoch || d[0x2694/4]!=fx)return 0;
    if(!PREP)return applied(e);
    vu *p=d+0x674/4;
    vu *hs=(vu*)p[26],*g=(vu*)p[30];
    unsigned mat=d[0x88c/4],tone=p[23],rgb=p[25];
    if(!mat || !tone || !rgb || !hs || !g || !g[2] || !g[3])return 0;
    for(unsigned i=0;i<12;i++)if(!hs[i])return 0;
    if(!live(h))return 0;
    GROUP(0x10112961)(h,mat);
    GROUP(0x100e271f)(h,tone);
    GROUP(0x100e26bd)(h,rgb);
    for(unsigned i=0;i<12;i++)((void(*)(unsigned,unsigned,unsigned))0x10112d71)(h,i,hs[i]);
    for(unsigned i=0;i<2;i++)((void(*)(unsigned,unsigned,unsigned,unsigned))0x10112ebf)(h,i,1,g[2+i]);
    __asm__ volatile("dmb ish":::"memory");
    if(!live(h))return 0;
    s[0x136c/4]=fx;
    return applied(e);
}
static void trace(unsigned i){
    number(z50_ms()-start);append(" ms  ");append(rows[i]->arg);append("  ");
    append(rows[i]->label);append("  mask=");number(d[0x66c/4]);
    append(" prep=");number(PREP);
    // Sample aligned colour registers for post-run diagnosis. This is
    // distinct from checking the pixels in the actual encoded MOV.
    const unsigned bases[]={0xb00,0x1400,0x3900,0x49f0,0x5544};
    unsigned sig=2166136261u;
    if(active(HANDLE)){
        for(unsigned k=0;k<5;k++)for(unsigned j=0;j<(k?16:5);j++)
            sig=(sig^REG32(0x20380000+bases[k]+j*4))*16777619u;
        append(" sample=");number(sig);
    }
    append("\r\n");
}
// Record both banks throughout a segment, not just the first 16 words.
// Hash aligned readbacks. These are diagnostic witnesses, not frame pixels.
static const unsigned check_at[4]={120,390,780,2600};
static unsigned witness(unsigned base,unsigned n){
    unsigned x=2166136261u;
    for(unsigned j=0;j<n;j++)x=(x^REG32(0x20380000+base+j*4))*16777619u;
    return x;
}
static void monitor(unsigned idx,unsigned phase,unsigned h){
    static const unsigned off[]={0x49f0,0x4a74,0x4afc,0x4b80,0x4c08,0x4c8c};
    if(!live(h))return;
    unsigned rgb[2]={0,0};
    for(unsigned i=0;i<6;i++)rgb[i&1]=rgb[i&1]*16777619u^witness(off[i],33);
    append("CHK ");number(idx);append(" ");number(z50_ms()-start);
    append(" RGB ");number(rgb[0]);append("/");number(rgb[1]);
    append(" HS ");number(witness(0x1400,192));append(" M ");number(d[0x66c/4]);
    // During REC XZ may prepare a job before Nikon latches its curve bank.
    // Re-submit the same profile on three later frames. Never rewrite the
    // resident profile or change movie state. Leave the last 2s stable.
    if(idx && phase<3 && live(h) && (z50_ms()-start-idx*MS)<930){
        unsigned e=fx&~64u;
        publish(e);
        int ok=applied(e)||recording_pass(h,e);
        append(ok?" AGAIN OK":" AGAIN MISS");
    }
    append("\r\n");
}

// P25 on DSC_0172 sometimes lags behind HS. Recurring all-zero register
// reads are inconclusive. Do not use that pattern as an acknowledgement.
// Re-send only prepared resident RGB tables at staggered offsets in REC.
static unsigned rgb_tick,rgb_sent,rgb_seen;
static void repeat_rgb(unsigned h,unsigned age){
    static const unsigned short at[]={50,170,239,323,465,542,621,708,864,958};
    if(rgb_tick>=sizeof(at)/sizeof(at[0]) || age<at[rgb_tick])return;
    if(!PREP || !live(h) || !applied(fx&~64u))return;
    vu *p=d+0x674/4;
    vu *rgb=(vu*)p[25];
    // Only the current job's own table vector and resident curve banks.
    if((unsigned)rgb!=(unsigned)d+0x748u)return;
    unsigned mask=0,expect=0,refs[6];
    for(unsigned i=0;i<6;i++){
        unsigned r=rgb[i];refs[i]=r;
        if(!r)continue;
        if((r&3) || r<(unsigned)d+0x890u || r+132>(unsigned)d+0x2690u)return;
        mask|=1u<<i;
        if(i==1)expect=REG32(r+64);
    }
    if((mask&42)!=42 || !live(h) || !applied(fx&~64u))return;
    while(rgb_tick<sizeof(at)/sizeof(at[0]) && age>=at[rgb_tick])rgb_tick++;
    GROUP(0x100e26bd)(h,(unsigned)refs);
    __asm__ volatile("dmb ish":::"memory");
    rgb_sent++;
    if(expect && active(h) && REG32(0x20384a74u+64)==expect)rgb_seen++;
}

static const char *run(void){
    stage="LEAVE MENU";
    for(unsigned i=0;i<60 && (z50_keys(a)&Z50_OK);i++)a->tk_dly_tsk(25);
    if(!available() || REC || PREP || (z50_keys(a)&Z50_OK))return "CANCEL";
    key(0x80000000);a->tk_dly_tsk(250);key(0);
    stage="LIVE VIEW";
    unsigned stable=0,prev=0,primed=0,ready=0;
    for(unsigned i=0;i<200;i++){
        a->tk_dly_tsk(25);
        if(!available() || REC || !own())return "CANCEL / REC TOO EARLY";
        unsigned h=HANDLE;
        // On cold entry, XZ can have no cached job yet. Ask the native
        // first-preview path to recover the four stock groups exactly once.
        if(!VALID(h))h=REG32(0xc180afc8);
        if(!VALID(h))h=REG32(0xc180afcc);
        if(PREP || !idle() || !VALID(h)){stable=0;continue;}
        if(prev!=h){prev=h;stable=0;}
        if(++stable<12)continue;
        if(!primed && !SEEN && !s[0x136c/4] && !d[0x2694/4]){
            primed=1;
            for(unsigned j=1;j<LIMIT;j++)if(cache[j].kind>=24){
                apply(&cache[j],0);changed=1;publish(0);break;
            }
        }
        if(!active(h))continue;
        if(!changed){publish(0);changed=1;}
        if(!applied(0) && (fx || d[0x2694/4]))REFRESH(s);
        if(colour_sources() && seed(h,0) && (applied(0) || (!fx && !d[0x2694/4]))){ready=1;break;}
    }
    if(!ready || !sources() || !active(HANDLE) || !changed || !own() || PREP ||
       (!applied(0) && (fx || d[0x2694/4])))return "ISP SOURCES NOT READY";
    stage="WAIT REC";
    if(REC || !available())return "CANCEL / REC TOO EARLY";
    status("LIVE");
    if(!line("READY / 18 x 3000 ms"))return "LOG WRITE FAILED";
    message("READY / REC AFTER MESSAGE","STOP AT 00:55",2600);
    unsigned t=z50_ms();
    while(!REC){
        if(!available() || !own())return "CANCEL";
        if(z50_ms()-t>60000)return "NO REC / TIMEOUT";
        a->tk_dly_tsk(20);
    }
    start=z50_ms();status("START REC");stage="OFF";trace(0);
    unsigned next=1,stable_since=start,phase=0;
    prev=HANDLE;
    while(REC==1){
        unsigned now=z50_ms(),elapsed=now-start;
        if(ERROR_CODE)return "REC ERROR";
        if(!available() || !own())return "CANCEL / CHANGED";
        unsigned h=HANDLE;
        if(prev!=h || !active(h)){prev=h;stable_since=now;}
        // A full start-of-record upload may replace the job and lose P23.
        // Recover the new stock source only during the initial OFF interval.
        if(next==1 && elapsed<MS-300 && now-stable_since>=500 && !TONES &&
           colour_sources() && active(h) && idle() && !d[0x66c/4]){
            if(seed(h,1))append("REC TONES RELOADED\r\n");
            stable_since=now;
        }
        if(next<LIMIT && elapsed>=next*MS){
            stage=rows[next]->label;
            if(elapsed-next*MS>650)return "MISSED STEP / ISP BUSY";
            if(now-stable_since>=400 && live(h)){
                unsigned e=apply(&cache[next],0);
                if(!applied(e) && !recording_pass(h,e)){
                    // A refresh can race with a native full configuration.
                    // Retry the same generation, never advance past a miss.
                    for(unsigned j=0;j<8 && !applied(e);j++){
                        if(!REC || !own() || !available())break;
                        a->tk_dly_tsk(20);
                        // On physical XZ PREP stays at 3 during the entire clip.
                        // Rebuild the sparse job on a fresh epoch. The preceding
                        // pass may have seen a competing full Nikon upload.
                        if(!live(h) || applied(e))continue;
                        if(!PREP)REFRESH(s);
                        if(!applied(e) && live(h)){
                            publish(e);
                            if(!applied(e) && PREP)recording_pass(h,e);
                            append("RETRY ");number(next);append(" ");
                            number(j+1);append(applied(e)?" OK\r\n":" MISS\r\n");
                        }
                    }
                    if(!applied(e)){status("MISSED");return "ISP NOT APPLIED";}
                }
                trace(next++);phase=0;rgb_tick=rgb_sent=rgb_seen=0;
            }
        }
        if(next>1 && now-stable_since>=400 &&
           h==HANDLE && elapsed>=MS*(next-1) && elapsed<MS*(next-1)+1050)
            repeat_rgb(h,elapsed-MS*(next-1));
        if(phase<4 && elapsed>=(next-1)*MS+check_at[phase] && elapsed<next*MS && live(h)){
            monitor(next-1,phase,h);
            if(phase==3 && next>1){
                append("RGB RETX ");number(next-1);append(" SENT ");number(rgb_sent);
                append(" READBACK ");number(rgb_seen);append("\r\n");
            }
            phase++;
        }
        // Vary sampling phase relative to the 25/30 fps cadence.
        unsigned age=elapsed-(next-1)*MS;
        a->tk_dly_tsk(next>1 && age<1050?17u:20u);
    }
    return next==LIMIT && z50_ms()-start>=LIMIT*MS?"DONE 18":"STOPPED EARLY";
}
int32_t video_main(const app_api_t *api,uint32_t argc,const char *arg){
    (void)argc;(void)arg;
    if((unsigned)api!=0x11e17aac || REG32(0x11e1fb9c)!=0x32205a58u)return -1;
    a=api;
    if(REC || PREP || *a->stop_request)return -2;
    if(MODE!=1 || a->settings_get(0x158e)!=1){
        message("SET DIAL TO VIDEO","THEN OPEN VIDEO LUT",2400);return -2;
    }
    unsigned *m=0;
    const char *result="CHECK CARD";
    if(!line("XZ / CAL VIDEO 1 CLIP / V5")){
        message("CANNOT WRITE LOG","CHECK CARD",2500);return -3;
    }
    if(!(m=a->malloc(0x34ec,0))){result="NOT ENOUGH MEMORY";goto done;}
    if(PARSE(m)<=0 || m[0]>128){result="CHECK MODS/MENU";goto done;}
    if(!(s=STATE()) || !s[0x1338/4] || !(d=(vu*)s[0x1334/4])){result="CHECK DIRECT4.ON";goto done;}
    for(unsigned i=11;i<m[0];i++){
        Row *r=(Row*)(m+64+5*i);
        if((r->op==6 || r->op==2 || r->op==3) && matches(r))orig=r;
    }
    for(unsigned i=0;i<LIMIT;i++){
        if(matches(&stills[i]))orig=&stills[i];
        if(matches(&movie[i]))orig=&movie[i];
        rows[i]=&standard[i];
    }
    epoch=EPOCH;initial=fx=FX;
    if(!orig || !own() || !copy_bank(&original,s,orig)){result="SELECT OFF FIRST";goto done;}
    append("START ");append(orig->arg);append("\r\n");
    message("LOADING ALL 18 LOOKS","WAIT FOR REC PROMPT",900);
    if(!preload()){result="PRELOAD FAILED";goto done;}
    result=run();
    if(start){append("END ");number(z50_ms()-start);append(" ms\r\n");}
    status("END TEST");
    // Never stop the user's movie. Leave the last look until they press REC.
    while(REC && !*a->stop_request && MODE==1)a->tk_dly_tsk(50);
    if(!*a->stop_request && !REC){
        a->tk_dly_tsk(500);
        for(unsigned i=0;i<80 && (PREP || !idle());i++)a->tk_dly_tsk(25);
    }
    if(changed && own() && idle()){
        if((fx&~64u)==original.kind && original.kind)publish(0);
        apply(&original,1);
        if(own() && FX==initial && matches(orig)){
            append("RESTORED ");append(orig->arg);append("\r\n");
        }else result="CHECK RESTORE";
    }else if(changed)result="STATE CHANGED / CHECK LUT";
done:
    append("STEP ");append(stage);append("\r\n");
    int ok=eq(result,"DONE 18");
    if(!REC && !*a->stop_request && !line(result)){result="LOG WRITE FAILED";ok=0;}
    message(result,ok?"ORIGINAL PROFILE RESTORED":stage,ok?1800:3000);
    if(m)a->free(m);
    return ok?0:-4;
}
