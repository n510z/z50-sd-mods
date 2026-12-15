// SPDX-License-Identifier: GPL-3.0-or-later
#include "z50_text.h"
typedef uint32_t U;
typedef volatile U V;
#define MAGIC 0x314b5850u
#define SD ((V*(*)(void))0x11e19671u)
#include "ctrl.h"
#define W(a) (*(V*)(a))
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
int debug_main(const app_api_t *api, uint32_t argc,const char *argv){
 (void)argc;(void)argv;
 if(W(0x11e147dc)!=0x314d5850 || W(0xc1816a40) || W(0xc24df5f4)!=1)return -1;
 V *g=ctrl();if(!g)return -1;
 z50_osd_save_t k;k.copy=0;
 int32_t ids[UI_TASK_COUNT];api->tk_dly_tsk(100);ui_suspend(ids);
 int rc=-1;
 if(z50_osd(api,&k.s) && k.s.w>=720 && k.s.h>=480){
  z50_osd_save(api,&k);
  if(k.copy){
   U paper=z50_yuv_pair(12,21,35),ink=z50_yuv_pair(245,246,247);
   U prev=~0u,draw=1,fail=0,saved=0;
   for(unsigned i=0;i<1500 && !*api->stop_request;i++){
    if(draw){
     text_line(&k.s,1,4," XM / REC LOG + LCD + PLAY",28,ink,paper);
     text_line(&k.s,1,5,g[1]?" STATUS    ON":" STATUS    OFF",28,g[1]?z50_yuv_pair(77,235,163):ink,paper);
     text_line(&k.s,1,6,g[1]?" OK        TURN OFF":" OK        TURN ON",28,ink,paper);
     text_line(&k.s,1,7," MENU      BACK",28,ink,paper);
     text_line(&k.s,1,8,fail?" BUSY / MEMORY / SD ERROR":" RESETS ON POWER OFF",28,ink,paper);
     text_line(&k.s,1,9,saved?" LOG SAVED   XMxxxxxx.LOG":g[1]?" I         SAVE LOG TO SD":" ",28,ink,paper);
     z50_osd_flush(api,&k.s);draw=0;
    }
    U key=z50_keys(api),edge=key&~prev;prev=key;
    if(edge&Z50_MENU)break;
    if((edge&Z50_I) && g[1]){saved=export_trace(api,g);fail=!saved;draw=1;}
    if(edge&Z50_OK){saved=0;fail=change(api,g,!g[1])!=0;draw=1;}
    api->tk_dly_tsk(20);
   }
   z50_osd_restore(api,&k);rc=0;
  }
 }
 ui_resume(ids);return rc;
}
