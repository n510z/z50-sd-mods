// SPDX-License-Identifier: GPL-3.0-or-later
// XA read-only LUT telemetry for EG1630WZ. All reports have fixed fields.
#include <stdint.h>
typedef volatile const unsigned *words;
#define GET(a) (*(volatile const unsigned *)(a))
#define STATE ((words (*)(void))0x11e19671u)
#define MOVIE GET(0xc24df5f4u)
#define LIVE (GET(0x20144110u)&1)
#define REC (*(volatile const uint8_t *)0xc18c0609u)
#define ACK 0x2001u
#define TAG 0x3141585au
#define HS_ALL 0x3ffc0u
static inline void barrier(void){__asm__ volatile("dmb ish" ::: "memory");}
static int heap(unsigned x) {return x>=0xc0000000u && x<0xcfffb000u && !(x&3);}
static int live(words d) {
    unsigned h=d[0x660/4];
    return MOVIE==1 && !REC && LIVE && !d[0x670/4] && heap(h) &&
        (h==GET(0xc180afc8u) || h==GET(0xc180afccu)) && !*(volatile const uint8_t *)(h+4);
}
static void report(unsigned page,unsigned *r) {
    r[0]=ACK;
    if(page==0){r[1]=TAG; r[2]=1; r[3]=MOVIE; r[4]=0x09a51858; return;}
    if(page>7){r[0]=0x201d;return;}
    if(MOVIE!=1){r[0]=0xa001;return;}
    words s=STATE();
    if(!s || !heap((unsigned)s)){r[0]=0x2019;return;}
    if(page==1){
        r[1]=s[0x1350/4];r[2]=s[0x133c/4];r[3]=s[0x136c/4];
        r[4]=(!!s[0x1338/4]) | (!!s[0x1354/4]<<1) | (!!s[0xb04/4]<<2) |
             (!!s[0x135c/4]<<3) | ((s[0x1360/4]&3)<<4) | (LIVE<<6) | (!!REC<<7);
        return;
    }
    if(page==2){
        for(unsigned i=0;i<3;i++) r[i+1]=s[0xa78/4+i];
        r[4]=s[0x1358/4];return;
    }
    words d=(words)s[0x1334/4];
    if(!heap((unsigned)d) || ((unsigned)d&63)){r[0]=0x2019;return;}
    if(page==3 || page==4) {
        if(page==4)d+=0x203c/4;
        r[1]=d[0x664/4];r[2]=d[0x668/4];r[3]=d[0x66c/4];
        r[4]= (!!d[0x670/4]) | (!!d[0x660/4]<<1) | (d[0x2694/4]<<8);
        return;
    }
    if(page==5){
        r[1]=d[4/4];r[2]=d[812/4];r[3]=d[0x334/4];r[4]=d[(0x330+812)/4];return;
    }
    unsigned epoch=s[0x133c/4];
    if(!live(d) || (d[0x664/4]&HS_ALL)!=HS_ALL || epoch!=d[0x668/4]){r[0]=0x2019;return;}
    barrier();
    unsigned changed=0,vs_base=0,vs_calc=0,nonzero=0,bank=page-6;
    // Compare only IMP0 HS low 12-bit coefficients, with aligned reads.
    // Return counts, never raw memory. One report per 6x32 bank.
    for(unsigned row=bank;row<12;row+=2){
        if(!live(d)){r[0]=0x2019;return;}
        for(unsigned i=0;i<16;i++){
            unsigned k=row*16+i;
            unsigned a=d[0xba8/4+k],b=d[(0xba8+0xa20)/4+k];
            unsigned v=GET(0x20381400u+k*4);
            for(unsigned j=0;j<2;j++,a>>=16,b>>=16,v>>=16){
                changed+=!!((a^b)&4095); vs_base+=!!((v^a)&4095);
                vs_calc+=!!((v^b)&4095);nonzero+=!!(v&4095);
            }
        }
    }
    barrier();
    if(!live(d) || s[0x133c/4]!=epoch || d[0x668/4]!=epoch){r[0]=0x2019;return;}
    r[1]=changed;r[2]=vs_base;r[3]=vs_calc;r[4]=nonzero;
}
unsigned xa_usb(unsigned a,words req,unsigned c,unsigned d){
    if(!req || req[0]!=32 || req[3]!=0xfeedu || req[5]!=TAG || req[6] || req[7])
        return ((unsigned (*)(unsigned,words,unsigned,unsigned))0x1053d677u)(a,req,c,d);
    unsigned reply[5]; for(unsigned i=0;i<5;i++) ((volatile unsigned *)reply)[i]=0;
    report(req[4],reply);
    ((void (*)(words,unsigned,unsigned,unsigned *,unsigned))0x1041998bu)(req,ACK,5,reply,0);
    return 0;
}

