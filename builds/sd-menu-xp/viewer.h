/* Independent LCD player. Fixed-size packed 720x480 Y0,Y1,U,V frames.
 * SD inputs never supply addresses, arbitrary paths or transfer sizes. */
#define FRAME_BYTES 691200u
#define INDEX_MAGIC 0x31565058u
static int same_screen(const app_api_t *a,const z50_osd_t *s){
 z50_osd_t t;
 return idle_movie(a) && z50_osd(a,&t) && t.w==720 && t.h==480 && t.color_stride==1440 &&
   s->color==t.color && s->alpha==t.alpha && s->alpha_stride==t.alpha_stride;
}
static void cover(const app_api_t *a,z50_osd_t *s,U y0,U y1){
 for(U y=y0;y<y1;y++){
  uint8_t *line=s->alpha+y*s->alpha_stride;
  for(U x=0;x<720;x++)line[x]=255;
 }
 a->cache_clean(s->alpha+y0*s->alpha_stride,(y1-y0)*s->alpha_stride);
}
static int clip(const app_api_t *a,z50_osd_t *s,const char *name,U *buf){
 z50_file_t f;
 char path[]="A:\\XPVIEW\\00000000.XPV";
 for(U i=0;i<8;i++){
  char ch=name[i];
  if(!((ch>='A' && ch<='Z') || (ch>='0' && ch<='9') || ch=='_'))return 0;
  path[10+i]=ch;
 }
 if(!z50_open_read(a,&f,path))return 0;
 int ok=0;
 if(z50_read(a,&f,buf,512)==512 && buf[0]==INDEX_MAGIC && buf[1]>0 && buf[1]<=6000 &&
   buf[2]>=16000 && buf[2]<=100000 && buf[3]==FRAME_BYTES){
  U frames=buf[1],us=buf[2],prev=~0u,paused=0;
  for(U j=0;j<8;j++)if(((char*)buf)[16+j]!=name[j])goto finish;
  U start=z50_ms();
  for(U i=0;i<frames;i++){
   if(!same_screen(a,s) || z50_read(a,&f,buf,FRAME_BYTES)!=FRAME_BYTES)goto finish;
   for(;;){
    if(!same_screen(a,s))goto finish;
    U keys=z50_keys(a),edge=keys&~prev;prev=keys;
    if(edge&Z50_MENU){ok=1;goto finish;}
    if(edge&Z50_OK)paused=!paused;
    U now=z50_ms();
    if(now-start>180000)goto finish;
    if(!paused && now-start>=i*us/1000)break;
    a->tk_dly_tsk(paused?20:2);if(paused)start+=z50_ms()-now;
   }
   a->memcpy(s->color,buf,FRAME_BYTES);
   a->cache_clean(s->color,FRAME_BYTES);
   if(!i)cover(a,s,0,480);
   a->tk_dly_tsk(1);
  }
  a->tk_dly_tsk(us/1000);ok=1;
 }
finish:
 a->file_close(&f);
 return ok;
}
static __attribute__((noinline)) int viewer(const app_api_t *a,z50_osd_t *s){
 if(!same_screen(a,s))return 0;
 uint8_t *heap=a->malloc(FRAME_BYTES+1088,0);
 if(!heap)return 0;
 U *idx=(U*)(((U)heap+63u)&~63u);
 int ok=0;
 z50_file_t f;
 if(z50_open_read(a,&f,"A:\\XPVIEW\\LIST.XPI")){
   U len=z50_read(a,&f,idx,1024);
   a->file_close(&f);
   if(len==1024 && idx[0]==INDEX_MAGIC && idx[1] && idx[1]<=63){
    U j=0,prev=~0u,draw=1;
    ok=1;
    for(U n=0;n<3000 && same_screen(a,s);n++){
     char *name=(char*)(idx+4+4*j);
     name[8]=0;
     if(draw){
      U p=z50_yuv_pair(12,21,35),q=z50_yuv_pair(245,246,247);
      text_line(s,1,5," XP / SD VIDEO",28,q,p);
      text_line(s,1,6," <            >   OK PLAY",28,q,p);
      text_line(s,5,6,name,8,z50_yuv_pair(77,235,163),p);
      text_line(s,1,7," OK PAUSE     MENU BACK",28,q,p);
      cover(a,s,160,256);z50_osd_flush(a,s);draw=0;
     }
     U key=z50_keys(a),edge=key&~prev;prev=key;
     if(edge&Z50_MENU)break;
     if(edge&Z50_LEFT){j=j?j-1:idx[1]-1;draw=1;}
     else if(edge&Z50_RIGHT){if(++j==idx[1])j=0;draw=1;}
     else if(edge&Z50_OK){
      if(!clip(a,s,name,idx+256)){ok=0;break;}
      draw=1;prev=~0u;
     }
     a->tk_dly_tsk(20);
    }
   }
 }
 a->free(heap);
 return ok;
}
