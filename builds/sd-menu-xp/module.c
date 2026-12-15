// SPDX-License-Identifier: GPL-3.0-or-later
#include "z50_text.h"
typedef uint32_t U;
typedef volatile U V;
#define MAGIC 0x314b5850u
#define SD ((V*(*)(void))0x11e19671u)
#include "ctrl.h"
#define W(a) (*(V*)(a))
#include "og30.h"
#include "viewer.h"
static __attribute__((noinline)) int change(const app_api_t *api,V *g,int on) {
 if(W(0xc1816a40) || W(0xc24df5f4)!=1)return -1;
 if(__atomic_exchange_n(&g[2],1,__ATOMIC_ACQUIRE))return -1;
 V *p=(V*)g[1];
 if(on && !p){
  p=api->malloc(0x5000,0);
  if(p && ((U)p<0xc0000000u || (U)p>0xdfffb000u || ((U)p&3u))) {api->free((void*)p);p=0;}
  if(p){
   api->bzero((void*)p,0x5000);
   p[0]=MAGIC;p[3]=(U)g;p[4]=0x31544d58u;g[1]=(U)p;
  }
 }else if(!on && p){
  g[1]=0;api->bzero((void*)p,0x5000);api->free((void*)p);
 }
 __atomic_store_n(&g[2],0,__ATOMIC_RELEASE);
 return (!!g[1]==!!on)?0:-1;
}
// Local manual export only, never from REC or USB context.
static int export_trace(const app_api_t *api,V *g){
 if(W(0xc1816a40)||W(0xc24df5f4)!=1||!g[1])return 0;
 if(__atomic_exchange_n(&g[2],1,__ATOMIC_ACQUIRE))return 0;
 V *p=(V*)g[1];
 int ok=0;
 if(p && p[4]==0x31544d58u){
  char path[]="A:\\XM000000.LOG";
  U t=z50_ms();
  for(U i=0;i<6;i++){path[10-i]="0123456789ABCDEF"[t&15];t>>=4;}
  z50_file_t f;
  if(z50_open_read(api,&f,path))api->file_close(&f);
  else{
   V *h=p+0x4580/4;
   h[0]=p[4];h[1]=p[5];h[2]=2;h[3]=2176;h[9]=p[6];h[10]=p[1];
   ok=z50_save(api,path,(void*)h,2176);
  }
 }
 __atomic_store_n(&g[2],0,__ATOMIC_RELEASE);
 return ok;
}

// XM owns 0..159 of its 256-byte saved packet header. Keep the four
// signatures in bytes 160..255 only. No raw DPB access and no second task.
#define FOUR 0x31503458u
static const uint16_t pos[20]={3196,2943,2604,1617,3565,2113,998,1706,563,3963,
 55*96+35,56*96+58,57*96+45,58*96+66,59*96+57,60*96+30,61*96+6,
 62*96+9,63*96+53,63*96+74};
static __attribute__((noinline)) int observe(V *g){
 if(__atomic_exchange_n(&g[2],1,__ATOMIC_ACQUIRE))return 0;
 int done=1;
 V *p=(V*)g[1];
 if((U)p>=0xc0000000u && (U)p<=0xdfffb000u && !((U)p&3u)
     && p[0]==MAGIC && p[3]==(U)g && p[4]==0x31544d58u){
  V *h=p+32;
  U count=h[41];
  if((!h[40] || h[40]==FOUR) && count<4 && (count==0 || h[40]==FOUR)){
   done=0;
   if(p[2]==0x4b584746u && h[0]==MAGIC && (h[2]&1) && h[3]==0x4500
      && h[6]==3840 && h[7]==2560 && h[23]<10 && h[1] && h[1]<=255){
    volatile uint8_t *s=(volatile uint8_t*)(h+42)+22*count;
    if(!count || s[-22]<h[1]){
     s[0]=(uint8_t)h[1];s[1]=(uint8_t)h[23];
     volatile uint8_t *y=(volatile uint8_t*)(h+64);
     for(U k=0;k<20;k++)s[k+2]=y[pos[k]];
     h[40]=FOUR;h[41]=count+1;done=(count==3);
    }
   }
  }
 }
 __atomic_store_n(&g[2],0,__ATOMIC_RELEASE);
 return done;
}
static __attribute__((noinline)) void watch(const app_api_t *api,V *g){
 // Run only after UI has resumed. Wait at most 3000 sleeps. No OSD here.
 for(U i=0;i<3000 && !*api->stop_request && !W(0xc1816a40);i++){
  if(observe(g))break;
  api->tk_dly_tsk(20);
 }
}
int debug_main(const app_api_t *api, uint32_t argc,const char *argv){
 (void)argc;(void)argv;
 if(W(0x11e147dc)!=0x314d5850 || W(0xc1816a40) || W(0xc24df5f4)!=1)return -1;
 V *g=ctrl();if(!g)return -1;
 z50_osd_save_t k;k.copy=0;
 int32_t ids[UI_TASK_COUNT];api->tk_dly_tsk(100);ui_suspend(ids);
 int rc=-1,armed=0;
 const char *status=0;
again:
 if(z50_osd(api,&k.s) && k.s.w>=720 && k.s.h>=480){
  z50_osd_save(api,&k);
  if(k.copy){
   U paper=z50_yuv_pair(12,21,35),ink=z50_yuv_pair(245,246,247);
   U prev=~0u,draw=1,fail=0,saved=0;
   for(unsigned i=0;i<1500 && !*api->stop_request;i++){
    if(draw){
     text_line(&k.s,1,4,W(0x104f0b2c)==0xf000f8df && W(0x104f0b30)==0x11e1fef1?" XP / PLAYER XN":" XP / PLAYER BASE",28,ink,paper);
     text_line(&k.s,1,5,g[1]?" STATUS    ON":" STATUS    OFF",28,g[1]?z50_yuv_pair(77,235,163):ink,paper);
     text_line(&k.s,1,6,g[1]?" OK        TURN OFF":" OK        TURN ON",28,ink,paper);
     text_line(&k.s,1,7,armed?" MENU      START PLAY 4":" MENU      BACK",28,ink,paper);
     text_line(&k.s,1,8,fail?" BUSY / MEMORY / SD ERROR":" RESETS ON POWER OFF",28,ink,paper);
     text_line(&k.s,1,9,saved?" LOG SAVED   XMxxxxxx.LOG":g[1]?" I         SAVE LOG TO SD":" ",28,ink,paper);
     text_line(&k.s,1,10,!g[1]?" ":armed?" RIGHT     DISARM":" RIGHT     ARM PLAY 4",28,ink,paper);
     text_line(&k.s,1,11,!g[1]?" ":((V*)g[1])[1]?" RESET WITH OFF / ON":armed?" PLAY WITHIN 60 SECONDS":" ",28,ink,paper);
     text_line(&k.s,1,1," LEFT      SD VIDEO",28,ink,paper);
     text_line(&k.s,1,2," DOWN      OG30 PREP",28,ink,paper);
     text_line(&k.s,1,3,status?status:" ",28,z50_yuv_pair(255,204,102),paper);
     cover(api,&k.s,32,384);
     z50_osd_flush(api,&k.s);draw=0;
    }
    U key=z50_keys(api),edge=key&~prev;prev=key;
    if((edge&Z50_DOWN) && !armed && !status){rc=2;break;}
    if((edge&Z50_LEFT) && !armed){
      status=viewer(api,&k.s)?0:" CHECK XPVIEW / SD / LCD";
      if(!idle_movie(api))break;
      draw=1;prev=~0u;
    }
    if(edge&Z50_MENU){if(armed)rc=1;break;}
    if((edge&Z50_RIGHT) && g[1] && !((V*)g[1])[1]){armed=!armed;draw=1;}
    if((edge&Z50_I) && g[1]){saved=export_trace(api,g);fail=!saved;draw=1;}
    if(edge&Z50_OK){armed=0;saved=0;fail=change(api,g,!g[1])!=0;draw=1;}
    api->tk_dly_tsk(20);
   }
   z50_osd_restore(api,&k);if(rc<0)rc=0;
  }
 }
 ui_resume(ids);
 if(rc==2){
   rc=0;status=prepare30(api);
   if(idle_movie(api)){ui_suspend(ids);goto again;}
   return 0;
 }
 if(rc==1){watch(api,g);return 0;}return rc;
}
