/* SPDX-License-Identifier: GPL-3.0-or-later
 * Z50 C2.60 XD. Only call the in-image WX/WZ routines in the verified XB.
 */
#include <stdint.h>
typedef volatile unsigned vu;
typedef struct {
    vu *y;
    volatile uint16_t *alpha;
    unsigned wh;
    uint16_t pitch, apitch;
} plane;
#define R(a) (*(vu *)(a))
#define STATE ((vu *(*)(void))0x11e19671)
#define MODE R(0xc24df5f4)
#define ACTIVE (R(0xd0395ec4)==0x3154474f)
#define WAIT ((void (*)(unsigned))R(0x11e17ad8))
#define REFRESH ((void (*)(vu *))0x11e1e7d5)
#define DISPLAY ((int (*)(plane *))0x11e1a641)
#define CACHE ((void (*)(const volatile void *,unsigned))R(0x11e17ac8))
#define RUN (R(0xd0395ee0)==0x314e5552)

// Called in the SD menu task, after the native task resume loop.
// Retry only while the photo display is returning, never during REC.
void resume_photo(void *tasks) {
    ((void (*)(void *))0x11e194f5)(tasks);
    if (MODE) return;
    vu *s=STATE();
    if(!s || !s[0x1338/4]) return;
    unsigned epoch=s[0x133c/4];
    for(unsigned n=0;n<4;n++){
        if(MODE || s[0x133c/4]!=epoch || s[0xb04/4]) break;
        if(*(volatile uint8_t*)0xc18c0609) break;
        if(n) WAIT(24);
        if(MODE || s[0x133c/4]!=epoch) break;
        REFRESH(s);
        if(s[0x136c/4]==s[0x1350/4]) break;
    }
}

// Width selection runs after the native row copy. ACT is also what the
// seven descriptor writers use. Do not depend on transient menu state.
unsigned row30(void) {
    return ACTIVE && MODE==1 && R(0xd038eae0)!=0x3532474f &&
        R(0xd038c000)!=0x314d5250 ? 30:0;
}

// Draw directly into the current 720x480 pair. Two pixels share chroma.
// Leave Nikon's own non-transparent pixels intact, including on removal.
unsigned badge(unsigned rate) {
    plane p;
    if(!DISPLAY(&p) || p.wh!=0x01e002d0 || (p.apitch&1)) return 0;
    if (RUN || MODE!=1 || *(volatile uint8_t*)0xc182c574) rate=0;
    const char *msg=rate==25 ? "OG 2560 25P" : "OG 2160 30P";
    const unsigned char *font=(const unsigned char *)0x11e1e53e;
    unsigned changes=0;
    for(unsigned y=0;y<22;y++) {
        vu *pix=(vu *)((uintptr_t)p.y+(54+y)*p.pitch+32);
        volatile uint16_t *al=(volatile uint16_t *)((uintptr_t)p.alpha+(54+y)*p.apitch+16);
        unsigned dirty=0;
        for(unsigned x=0;x<73;x++) {
            unsigned a=al[x], old=pix[x];
            if(a && !(a==0xe2e2 && (old==0x80802121 || old==0x8080ebeb ||
                                      old==0x3389baba))) continue;
            if(!rate || (y<2 || y>=20 ? (x<1 || x>=72) : 0)) {
                if(a){al[x]=0;dirty=1;}
                continue;
            }
            unsigned v=0x80802121;
            if(x>=4 && x<70 && y>=4 && y<18) {
                unsigned j=(x-4)/6, i=(x-4)%6;
                unsigned glyph=msg[j]-32;
                if(i<5 && (font[glyph*7+(y-4)/2] & (16u>>i)))
                    v=j<2 ? 0x3389baba : 0x8080ebeb;
            }
            if(a && old==v) continue;
            pix[x]=v; al[x]=0xe2e2; dirty=1;
        }
        if(dirty) {
            CACHE(pix,73*4);
            CACHE(al,73*2);
            changes++;
        }
    }
    return changes;
}
