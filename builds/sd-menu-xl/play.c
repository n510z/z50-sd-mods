// SPDX-License-Identifier: GPL-3.0-or-later
// Pixel probes for OG25 playback only.  No file access and no writes to the display.
#include <stdint.h>
typedef uint32_t U;
typedef volatile U V;
typedef volatile uint8_t B;
#define W(a) (*(V*)(a))
#define LCD(n) W(0x20144000u+(n))
#define BARRIER() __asm__ volatile("dmb ish" ::: "memory")
#define FN(n) __attribute__((used,noinline,section(".xk_" #n)))
#define SD ((V*(*)(void))0x11e19671u)
#define MAGIC 0x314b5850u
#define READY 0x4b584746u
#define PAYLOAD 0x4500u
#include "ctrl.h"
FN(lock) static V *lock(void){
 V *g=ctrl();
 if(!g || !g[1] || __atomic_exchange_n(&g[2],1,__ATOMIC_ACQUIRE))return 0;
 V *s=(V*)g[1];
 if((U)s>=0xc0000000u && (U)s<=0xdfffb000u && !((U)s&3u) && s[0]==MAGIC) return s;
 __atomic_store_n(&g[2],0,__ATOMIC_RELEASE);return 0;
}
FN(unlock) static void unlock(V *s){
 V *g=(V*)s[3];
 __atomic_store_n(&g[2],0,__ATOMIC_RELEASE);
}
FN(valid) static int valid(U base,U n){
 return base>=0x80000000u && base<0xff000000u-n && !(base&3u);
}
// Save 96x64 Y and 48x32 interleaved chroma pairs from a registered decoder surface.
FN(source) static U source(V *h,V *a) {
 V *pool=(V*)0xc1f69c4cu, *slots=(V*)0xc1f7684cu;
 U p=pool[1], y=a[0],uv=a[1],step=slots[1]-slots[0];
 h[18]=p;h[19]=pool[0x54/4];h[20]=slots[0];h[21]=step;h[22]=slots[10];
 if((pool[0]&255)!=13 || (pool[42]&255)!=1 || pool[21]!=0x9a3f800 ||
     pool[41]!=0x9a3f800 || !valid(p,0x9a3f800) || (p&31) ||
     slots[0]!=p || step!=0xe10000 || slots[10]) return 0;
 U i=0;
 for(;i<10;i++) if(y==p+i*0xe10000 && slots[i]==y) break;
 h[23]=i;
 if(i>=10 || uv-y!=0x960000 || a[2]!=3840 || a[3]!=2560) return 0;
 B *out=(B*)h+256;
 for(U r=0;r<64;r++){
  B *row=(B*)(y+(r*40+20)*3840);
  for(U c=0;c<96;c++) *out++=row[c*40+20];
 }
 for(U r=0;r<32;r++){
  B *row=(B*)(uv+(r*40+10)*3840);
  for(U c=0;c<48;c++){*out++=row[c*80+20];*out++=row[c*80+21];}
 }
 return 1;
}
// Same display register layout as rmt152.c. Scanout may lag the input by a frame.
FN(panel) static U panel(V *h){
 U on=LCD(0x110),fmt=LCD(0x200),wh=LCD(0x204),bank=(LCD(0x260)>>8)&3;
 U w=wh&65535,H=wh>>16,base=LCD(0x210+4*bank),uv=LCD(0x220+4*bank);
 U sy=LCD(0x240)&65535,suv=LCD(0x250)&65535;
 h[24]=on;h[25]=fmt;h[26]=wh;h[27]=bank;h[28]=base;h[29]=uv;h[30]=sy;h[31]=suv;
 if(!(on&1) || w<320 || w>720 || H<200 || H>480 || (w&1) || (H&1) ||
    sy<w || sy>2048 || !valid(base,sy*H)) return 0;
 B *out=(B*)h+256+9216;
 // Sample left to right with centre offsets, no floating point.
 for(U r=0;r<60;r++){
  B *row=(B*)(base+((2*r+1)*H/120)*sy);
  for(U x=0;x<90;x++) *out++=row[(2*x+1)*w/180];
 }
 if((fmt&255)!=4 || suv<w || suv>2048 || !valid(uv,suv*(H/2)))return 2;
 for(U r=0;r<30;r++){
  B *row=(B*)(uv+((2*r+1)*H/120)*suv);
  for(U x=0;x<45;x++){U col=((2*x+1)*w/180)*2;*out++=row[col];*out++=row[col+1];}
 }
 return 6;
}
FN(capture) void capture(V *a){
 V *m=(V*)0xc1f6a898;
 if(m[1]!=3840 || m[2]!=2560 || W(0xc1816a40)!=0) return;
 V *s=lock();
 if(!s)return;
 U n=s[1]+1;s[1]=n;
 if(n!=1 && (n&3)!=0){unlock(s);return;}
 V *h=s+32;
 s[2]=0;BARRIER();
 h[0]=MAGIC;h[1]=n;h[2]=0;h[3]=PAYLOAD;
 for(U i=0;i<12;i++)h[4+i]=a[i];
 h[16]=m[1];h[17]=m[2];h[23]=0xffffffff;
 h[32]=m[4];h[33]=m[5];h[34]=W(0xc24df5f4);
 U flags=source(h,a);
 // No arbitrary screen grab: sample only when the OG decoder buffer is validated.
 if(flags)flags|=panel(h);
 h[2]=flags;
 BARRIER();s[2]=READY;unlock(s);
}
// 80x56 OSD luma and alpha in the source area of a live packet.
FN(osd) static U osd(V *h) {
 U wh=LCD(0x2204),base=LCD(0x2440),alpha=LCD(0x24c0);
 U sy=LCD(0x2500)&65535,sa=LCD(0x2540)&65535;
 h[36]=wh;h[37]=sy;h[38]=sa;h[39]=LCD(0x2200);
 if(!(LCD(0x2110)&1) || wh!=0x01e002d0u || sy<1440 || sy>4096 ||
    sa<720 || sa>2048 || !valid(base,sy*480) || !valid(alpha,sa*480))return 0;
 B *out=(B*)h+256;
 for(U i=0;i<56;i++){
  U y=((2*i+1)*480)/112;
  B *row=(B*)(base+sy*y),*a=(B*)(alpha+sa*y);
  for(U j=0;j<80;j++){
   U x=j*9+4;
   out[4480]=a[x];*out++=row[(x>>1)*4+(x&1)];
  }
 }
 return 8;
}
#define RESP ((int(*)(U*,U,U,U*,U))0x1041998bu)
#define SEND ((int(*)(U*,void*,U,U))0x104198fdu)
#define RX ((U*(*)(void))0x10419811u)
#define CAP ((U(*)(void))0x10419825u)
FN(transfer) int transfer(U data,U *ctx) {
 U r[5]={0xa001,0,0,0,0}; int sent=0;
 if(ctx[0]!=32 || ctx[3]!=0xfeeb || ctx[4]!=MAGIC || ctx[5]>1 || ctx[6] || ctx[7]){
  r[0]=0x201d;goto answer;
 }
 if(W(0xc24df5f4)!=1 || W(0xc1816a40)!=0)goto answer;
 V *s=lock();
 if(!s)goto answer;
 if(!data){unlock(s);return 1;}
 U *out=RX();
 if(!out || CAP()<PAYLOAD){unlock(s);goto answer;}
 if(ctx[5]==1){
  for(U i=0;i<PAYLOAD/4;i++)out[i]=0;
  out[0]=MAGIC;out[1]=s[1];out[3]=PAYLOAD;out[2]=panel(out)|osd(out);out[35]=1;
 } else {
  if(s[2]!=READY){unlock(s);goto answer;}
  V *h=s+32;U flags=h[2];
  for(U i=0;i<PAYLOAD/4;i++){
   out[i]=(i<64 || (i<2368 && (flags&1)) || (i>=2368 && i<3718 && (flags&2)) ||
        (i>=3718 && i<4393 && (flags&4))) ? h[i] : 0;
  }
 }
 unlock(s);
 r[1]=PAYLOAD;r[2]=out[1];r[3]=out[2];r[4]=MAGIC;
 sent=SEND(ctx,out,PAYLOAD,0x1388);
 r[0]=sent?0x2001:0x2007;
 answer:
 RESP(ctx,0x2001,5,r,(data&&!sent)?1:0);return sent;
}

