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
FN(extra) static int extra(U data,U *ctx);
FN(transfer) int transfer(U data,U *ctx) {
 U r[5]={0xa001,0,0,0,0}; int sent=0;
 if(ctx[5]>=2)return extra(data,ctx);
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

// XM: the heap belongs to the menu module. Never expose a pointer supplied by the host.
#define XM 0x31544d58u
#define TRACE 0x4600
#define STATE(a) (*(B*)(a))
#define CP ((void *(*)(void*,const void*,U))0x10172fb4u)
FN(event) void event(U value,U kind){
 V *s=lock();if(!s)return;
 if(s[4]==XM){
  U n=s[5]+1;
  V *p=s+TRACE/4+((n-1)&31)*16;
  p[0]=n;p[1]=kind;p[2]=value;p[3]=W(0xc1816a40);p[4]=W(0xc1816a44);
  p[5]=W(0xc24dfb0c);p[6]=W(0xc18c0650);p[7]=W(0xc233f2e8);
  p[8]=W(0xc180a808);p[9]=W(0xc180a80c);
  p[10]=W(0xc18c0e1c);p[11]=W(0xc18c0e20);
  p[12]=W(0xd038eaec);p[13]=W(0xd0395ec4);p[14]=W(0xd038eae4);p[15]=s[6];
  BARRIER();s[5]=n;
 }
 unlock(s);
}
// Reserve one 17,280 byte tile per existing PTP data packet.
FN(tile) static int tile(U *out,U plane,U index){
 U osd=plane>=2,off=osd?0x2000:0;
 U stride=plane==2?1440:720, lines=plane==2?12:24;
 U wh=LCD(0x204+off),fmt=LCD(0x200+off);
 U bank=osd?0:(LCD(0x260)>>8)&3;
 U pitch=LCD(osd?(plane==2?0x2500:0x2540):(plane?0x250:0x240))&65535;
 U addr=osd?LCD(plane==2?0x2440:0x24c0):LCD((plane?0x220:0x210)+bank*4);
 U height=plane==1?240:480;
 if(!(LCD(0x110+off)&1)||wh!=0x01e002d0u||(!osd&&(fmt&255)!=4)||
   index*lines+lines>height||pitch<stride||pitch>4096||!valid(addr,pitch*height))return 0;
 out[4]=plane;out[5]=index;out[6]=bank;out[7]=pitch;out[8]=fmt;
 U src=addr+index*lines*pitch;
 for(U j=0;j<lines;j++)CP((uint8_t*)out+128+j*stride,(void*)(src+j*pitch),stride);
 return 1;
}
// Let Nikon decide whether Play is available. Do not change USB, capture or storage state.
FN(button) static U button(U k){
 // FEE8 compatible names. Pulses only, no shutter, delete or REC.
 U word=k<4?0:1;
 U mask=k<4?(16u<<k):k==4?1:k==5?2:k==6?0x8000:0x400;
 V *keys=(V*)0xc1f94b84;
 U a[12],msg[2]={0,(U)a};
 if(keys[1] || keys[0]&0xc00000f0u || keys[4] || keys[5])return 0;
 for(U i=0;i<12;i++)a[i]=keys[i];
 a[word]|=mask;
 ((void (*)(U*))0x101acc7bu)(msg);
 U down=(keys[word]&mask)?2:0;
 ((int (*)(U))0x10036094u)(130);
 for(U i=0;i<12;i++)a[i]=keys[i];
 a[word]&=~mask;a[4]=a[5]=0;
 ((void (*)(U*))0x101acc7bu)(msg);
 return down|(!(keys[word]&mask));
}
// FEE9, single tap built locally. No host-provided event pointers.
FN(tap) static U tap(U xy){
 U num=W(0xc1f95018);
 if((xy&65535)>=720 || xy>>16>=480 || W(0xc1f94e8c)!=0x53495054 ||
    W(0xc1f9501c)!=720 || W(0xc1f95020)!=480)return 0;
 U e[15];((void (*)(U*,U))0x10173019u)(e,60);
 e[1]=num;e[2]=0x01000101;e[4]=(xy<<16)|0x60;e[5]=(xy>>16)|65536;e[10]=xy;
 for(U i=0;i<2;i++){
  ((int (*)(U,U*))0x10214635u)(0,e);
  ((int (*)(U*))0x1021472bu)(e);
  e[2]=0x100;e[4]=xy<<16;
 }
 if(W(0xc1f95018)==num)W(0xc1f95018)=num+1;
 return 3;
}
// 2 log, 3..6 LCD planes, 7 Play pulse, 8 RAM session marker.
FN(extra) static int extra(U data,U *ctx){
 U r[5]={0xa001,0,0,0,0}; int sent=0;
 U cmd=ctx[5],idx=ctx[6];
 if(ctx[0]!=32 || ctx[3]!=0xfeeb || ctx[4]!=MAGIC || cmd<2 || cmd>9 ||
    ctx[7]!=XM || (cmd<=6 && idx>=40) || (cmd==2&&idx) || (cmd==7 && idx>7)){
   r[0]=0x201d;goto answer;
 }
 if(W(0xc24df5f4)!=1 || W(0xc1816a40)!=0)goto answer;
 V *s=lock();
 if(!s)goto answer;
 if(s[4]!=XM)goto reject;
 if(!data){unlock(s);return 1;}
 U *out=RX();
 if(!out || CAP()<PAYLOAD)goto reject;
 for(U i=0;i<PAYLOAD/4;i++)out[i]=0;
 out[0]=XM;out[1]=s[5];out[2]=cmd;out[3]=PAYLOAD;
 if(cmd==2)CP(out+32,(void*)(s+TRACE/4),2048);
 else if(cmd==7)out[4]=button(idx);
 else if(cmd==9)out[4]=tap(idx);
 else if(cmd==8)s[6]=idx;
 else if(!tile(out,cmd-3,idx))goto reject;
 out[9]=s[6];out[10]=s[1];
 unlock(s);
 r[1]=PAYLOAD;r[2]=out[1];r[3]=out[2];r[4]=XM;
 sent=SEND(ctx,out,PAYLOAD,0x1388);
 r[0]=sent?0x2001:0x2007;goto answer;
 reject:
 unlock(s);
 answer:
 RESP(ctx,0x2001,5,r,(data&&!sent)?1:0);return sent;
}


