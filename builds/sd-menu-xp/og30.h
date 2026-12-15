/* Same size setters as XM, split across two observed, settled transitions.
 * Never set a layout, pool address, queue, or REC flag here. */
#define OGT 0x3154474fu
static int idle_movie(const app_api_t *api){
 return !*api->stop_request && W(0xc24df5f4)==1 && !W(0xc1816a40) && !W(0xc24dfb0c);
}
static int profile(const app_api_t *api){
 return idle_movie(api) && W(0xd0395ec0)==OGT && !W(0xd038eae0) && !W(0xd038eae8)
   && W(0xd038eae4)!=0x52353247 && W(0xd038c000)!=0x314d5250;
}
static int quiet(void){
 return !*(volatile uint8_t*)0xc18c0609 && !W(0xc18db680) && !W(0xc18dba20) &&
  !W(0xc18dba30) && !W(0xc18dba40) && !W(0xc18dbb40) && !W(0xc18dbb50) &&
  !W(0xc18dba34) && !W(0xc18dba44) && W(0xc18c0650)<10 && W(0xc233f2e8)<10;
}
static int layout(int fullhd){
 if(!quiet() || W(0xd0395ec4)!=OGT || W(0xc261ee70)!=0x8af00000 ||
    W(0xc261ee30)!=0xede3b000 || W(0xc1f1e6e4)!=0x220b000)return 0;
 if(fullhd)return (W(0xc18fae0c)&255)==6 && !W(0xd038eaec) &&
    W(0xc261ee28)==0xefc2c000 && W(0xc261ee74)==0xbb4e8000 && W(0xc1f1ee34)==0x305e8000 &&
    W(0xc261ee2c)==0xef194000 && W(0xc1f1e7b4)==0x1359000;
 return (W(0xc18fae0c)&255)==5 && W(0xd038eaec)==0x33475657 &&
    W(0xc261ee28)==0xf236ac00 && W(0xc261ee74)==0xb987d000 && W(0xc1f1ee34)==0x2e97d000 &&
    W(0xc261ee2c)==0xf1c5ac00 && W(0xc1f1e7b4)==0x3e1fc00;
}
static int settle(const app_api_t *api,int fullhd,U minimum){
 U stable=0;
 for(U i=1;i<=80;i++){
   api->tk_dly_tsk(100);
   if(!profile(api))return 0;
   if(i>=minimum && !((i-minimum)&1)){
     stable=layout(fullhd)?stable+1:0;
     if(stable==3)return 1;
   }
 }
 return 0;
}
static __attribute__((noinline)) const char *prepare30(const app_api_t *api){
 const U fhd[3]={1,4,0};
 const char *ready=" OG30 MAP READY";
 if(!profile(api))return " SELECT OG30 FIRST / BUSY";
 if(!quiet())return " BUSY - DO NOT RECORD";
 if(layout(0))return settle(api,0,1)?ready:" MAP UNSTABLE - NO REC";
 if(!layout(1)){
   if((W(0xc18fae0c)&255)!=5)return " CHECK MOVIE MODE";
   ((U(*)(void*,const U*,U))0x1041e109u)((void*)0xc1834f78,fhd,3);
 }
 if(!settle(api,1,37))return " FHD NOT READY - NO REC";
 if(!profile(api) || !layout(1))return " FHD CHANGED - NO REC";
 ((U(*)(void))0x10429b8bu)();
 return settle(api,0,40)?ready:" OG30 NOT READY - NO REC";
}
