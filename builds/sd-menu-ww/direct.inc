/* SPDX-License-Identifier: GPL-3.0-or-later
 * Relative Z50 C2.60 video pipeline. Keep the original table writers.
 * No DMA, file operations or dynamic allocation in imp_config. */
typedef struct {
    unsigned magic,cube;
    int16_t m[9];
    uint16_t rgb[3][65];
    int16_t hs[6][32];
    uint16_t gain[5],reserved;
    unsigned crc;
} d4_file;
_Static_assert(sizeof(d4_file)==816,"D4P1");
typedef const uint16_t *tab;
typedef const void *param;
typedef struct {
    _Alignas(4) uint16_t rgb[6][66],hs[12][32],gain[2][258];
} d4_tables;
typedef struct {
    unsigned handle,seen,epoch,mask,busy;
    param p[53];
    tab r[6],h[22],y[4];
    _Alignas(4) uint16_t matrix[88],source_matrix[10];
    tab pending;
    d4_tables src,dst;
} d4_job;
typedef struct direct {
    d4_file profile[2];
    d4_job job[2];
} direct_t;

static void direct_scan(state_t *s,unsigned on) {
    if (on && !s->pipeline) {
        uint8_t *buf=API->malloc(sizeof(direct_t)+63,0);
        if (buf) {
            direct_t *d=(void *)(((unsigned)buf+63)&~63u);
            API->bzero(d,sizeof *d);
            barrier();
            s->pipeline=d; /* Resident like state_t. Never freed while jobs run. */
        }
    }
    if (s->direct_on!=on) { s->hue_slot=0; s->epoch++; }
    s->direct_on=on;
}
static unsigned direct_load(state_t *s,char *path,unsigned crc) {
    if (!s->pipeline) return 0;
    uint8_t *buf=API->malloc(sizeof(d4_file)+128,0);
    if (!buf) return 0;
    d4_file *d=(void *)(((unsigned)buf+63)&~63u);
    unsigned id=0;
    if (read_sd(path,d,sizeof(*d)+1)!=sizeof(*d) || d->magic!=0x31503444u ||
        d->cube!=crc || d->reserved || crc3((const uint8_t *)d,812)!=d->crc) goto done;
    for (int i=0;i<9;i++) {
        int v=d->m[i]-(i%4==0?1024:0);
        if (v>160 || v< -160 || (!(i%3)&&v)) goto done;
    }
    for (int i=0;i<3;i++) for (int j=0;j<65;j++) {
        int v=d->rgb[i][j];
        if (v>4096 || (j && v<d->rgb[i][j-1])) goto done;
    }
    for (int i=0;i<5;i++) if (d->gain[i]<512 || d->gain[i]>1536) goto done;
    for (int i=0;i<6;i++) for (int j=0;j<32;j++) {
        int v=d->hs[i][j];
        if (v>1024 || v< -1024 || (i==2 && v!= -d->hs[1][j]) ||
            (i==3 && v!=d->hs[0][j])) goto done;
    }
    unsigned b=s->hue_slot&1;
    API->memcpy(&s->pipeline->profile[b],d,sizeof(*d));
    id=3+b;
done:
    API->free(buf);
    return id;
}
static int signed13(int v) {return ((v&8191)^4096)-4096;}
/* Full-range BT.709 as in direct4.py, Q12: T = RGB->YCbCr, TI = inverse. */
static const int16_t T12[9]={871,2929,296,-469,-1579,2048,2048,-1860,-188};
static const int16_t TI12[9]={4096,0,6450,4096,-767,-1917,4096,7601,0};
static int row3(tab a,int r) {return signed13(a[3*r])+signed13(a[3*r+1])+signed13(a[3*r+2]);}
static int near48(int v,int c) {return v>=c-48 && v<=c+48;}
static unsigned matrix4(d4_job *j,const d4_file *d,tab a) {
    int s0=row3(a,0),s1=row3(a,1),s2=row3(a,2);
    int ycc=near48(s0,512) && near48(s1,0) && near48(s2,0);
    /* WW: the C2.60 movie P[0x15] on the camera is the RGB CMAT, rows ~1024
     * (990 29 6 / 4 1023 -3 / 0 17 1007, 15.12.2026). WP..WV rejected it, so
     * the D4P matrix was never applied in Live View or REC. D4P stores a
     * relative YCbCr matrix: on the RGB side use TI*m*T, neutral greys kept. */
    int rgb=near48(s0,1024) && near48(s1,1024) && near48(s2,1024);
    if (!ycc && !rgb) return 0; /* unrecognised layout */
    int k3[9];
    if (ycc) for (int i=0;i<9;i++) k3[i]=d->m[i];
    else {
        int q[9];
        for (int r=0;r<3;r++) for (int c=0;c<3;c++) {
            int v=0;
            for (int b=0;b<3;b++) v+=d->m[3*r+b]*T12[3*b+c];
            q[3*r+c]=(v+512)>>10;
        }
        for (int r=0;r<3;r++) for (int c=0;c<3;c++) {
            int v=0;
            for (int b=0;b<3;b++) v+=TI12[3*r+b]*q[3*b+c];
            k3[3*r+c]=(v+8192)>>14;
        }
    }
    if (a!=j->source_matrix) copy_field((char *)j->matrix,(const char *)a,176);
    else j->matrix[9]=a[9];
    for (int r=0;r<3;r++) for (int c=0;c<3;c++) {
        int v=512;
        for (int k=0;k<3;k++) v+=k3[3*r+k]*signed13(a[3*k+c]);
        v>>=10;
        if (v< -4096 || v>4095) return 0;
        j->matrix[3*r+c]=(a[3*r+c]&0xe000)|(v&8191);
    }
    if (a!=j->source_matrix) j->p[21]=j->matrix;
    else j->pending=j->matrix;
    return 1;
}
static int ramp65(tab a) {
    for (int k=0;k<65;k++) if (a[k]!=(k<64?64u*k:4095u)) return 0;
    return !a[65];
}
static unsigned rgb4(uint16_t *to,tab a,tab curve) {
    if (a[65] || !a[64] || a[64]<a[63]) return 0;
    for (int k=0;k<65;k++) {
        unsigned v=a[k];
        if (v>4095) return 0;
        unsigned i=v>>6,x=v&63;
        v=(curve[i]*(64-x)+curve[i+1]*x+32)>>6;
        to[k]=v>4095?4095:v;
    }
    to[65]=a[65];
    return 1;
}
static unsigned gain4(uint16_t *to,tab a,tab g) {
    for (int k=0;k<=256;k++) {
        unsigned f;
        if (k<=32) f=g[0];
        else if (k>=224) f=g[4];
        else {
            int i=k<64?0:k<128?1:k<192?2:3;
            int x=i==0?(k-32)*2:i==3?(k-192)*2:k-i*64;
            f=(g[i]*(64-x)+g[i+1]*x+32)>>6;
        }
        if (a[k]>16383) return 0;
        unsigned v=(a[k]*f+512)>>10;
        to[k]=v>16383?16383:v;
    }
    to[257]=a[257];
    return 1;
}
static int sx12(unsigned x) {return (int)((x&4095)^2048)-2048;}
static void hs4(d4_job *j,const d4_file *d,int b) {
    for (int i=b;i<12;i+=2) {
        int r=i>>1,x=b+(r&1)*2;
        for (int k=0;k<32;k++) {
            int a=sx12(j->src.hs[x][k]),c=sx12(j->src.hs[x+4][k]);
            int v=(d->hs[r&~1][k]*a+d->hs[r|1][k]*c+128)>>8;
            unsigned orig=j->src.hs[i][k];
            if (r>=4) v+=sx12(orig);
            if (v>2047) v=2047;
            if (v< -2048) v= -2048;
            j->dst.hs[i][k]=(orig&0xf000)|(v&4095);
        }
        j->h[i]=j->dst.hs[i];
    }
}
/* Keep separate stock snapshots per IMP. A changed selection may reuse
 * previous complete groups if an AWB-only update omits the entire group.
 * Never synthesize missing banks within a fresh group or replay G/Y2Y. */
static unsigned prepare4(d4_job *j,const d4_file *d,param const *p,unsigned changed) {
    API->memcpy(j->p,p,sizeof j->p);
    unsigned mask=0;
    j->pending=0;
    if (p[21]) {
        copy_field((char *)j->source_matrix,p[21],20);
        j->seen|=1u<<20;
        if (d) mask=matrix4(j,d,p[21]);
    } else if (changed && (j->seen&(1u<<20))) {
        j->pending=j->source_matrix;
        if (d) mask=matrix4(j,d,j->source_matrix);
    }
    const tab *r=p[25],*h=p[26],*y=p[30];
    if (r || changed) {
        if (r) j->seen&=~63u;
        for (int i=0;i<6;i++) {
            if (r && r[i]) {
                API->memcpy(j->src.rgb[i],r[i],132);
                j->seen|=1u<<i;
            }
            tab a=(j->seen&(1u<<i))?j->src.rgb[i]:0;
            j->r[i]=a;
            if (a && d && rgb4(j->dst.rgb[i],a,d->rgb[i>>1])) {
                j->r[i]=j->dst.rgb[i];
                mask|=2;
            }
        }
        /* WW: movie Live View gets only bank 1 (odd) as an identity ramp, while
         * the standby picture uses bank 0: the curve showed only in REC
         * (camera 15.12.2026). Mirror it into bank 0; bit 24 = bank 0 holds it. */
        for (int i=0;i<6;i+=2) {
            if ((j->seen&(1u<<i)) || !(j->seen&(2u<<i)) || !ramp65(j->src.rgb[i+1])) continue;
            if (d && rgb4(j->dst.rgb[i],j->src.rgb[i+1],d->rgb[i>>1])) {
                j->r[i]=j->dst.rgb[i];
                j->seen|=1u<<24;
                mask|=2;
            } else if (j->seen&(1u<<24)) j->r[i]=j->src.rgb[i+1];
        }
        if (!d) j->seen&=~(1u<<24);
        if (j->seen&63) j->p[25]=j->r;
    }
    if (h || changed) {
        if (h) j->seen&=~(4095u<<6);
        for (int i=0;i<22;i++) {
            if (i>=12) { j->h[i]=h?h[i]:0; continue; }
            if (h && h[i]) {
                API->memcpy(j->src.hs[i],h[i],64);
                j->seen|=1u<<(6+i);
            }
            j->h[i]=(j->seen&(1u<<(6+i)))?j->src.hs[i]:0;
        }
        for (int b=0;b<2;b++) {
            unsigned all=0x555u<<(6+b);
            if (d && (j->seen&all)==all) { hs4(j,d,b); mask|=4; }
        }
        if (j->seen&(4095u<<6)) j->p[26]=j->h;
    }
    if (y || changed) {
        if (y) j->seen&=~(3u<<18);
        for (int i=0;i<2;i++) {
            j->y[i]=y?y[i]:0;
            if (y && y[i+2]) {
                API->memcpy(j->src.gain[i],y[i+2],516);
                j->seen|=1u<<(18+i);
            }
            tab a=(j->seen&(1u<<(18+i)))?j->src.gain[i]:0;
            j->y[i+2]=a;
            if (a && d && gain4(j->dst.gain[i],a,d->gain)) {
                j->y[i+2]=j->dst.gain[i];
                mask|=8;
            }
        }
        if (j->seen&(3u<<18)) j->p[30]=j->y;
    }
    return mask;
}
__attribute__((naked,noinline)) static unsigned config_original(unsigned,param const *,unsigned,unsigned) {
    __asm__ volatile("push.w {r4,r5,r6,r7,r8,lr}\n mov r5,r1\n mov r4,r0\n mov.w r7,#0\n"
                     "movw ip,#0x19ff\n movt ip,#0x100e\n bx ip\n");
}
unsigned sd_direct(unsigned h,param const *p,unsigned init,unsigned arg) {
    state_t *s=state();
    if (!s || !s->pipeline || !p || !h) return config_original(h,p,init,arg);
    unsigned inst=*(volatile uint8_t *)(h+4);
    if (inst>1) return config_original(h,p,init,arg);
    d4_job *j=&s->pipeline->job[inst];
    if (j->busy || (inst==1 && p[51])) return config_original(h,p,init,arg);
    unsigned off=!s->direct_on;
    /* Nikon never rewrites movie bank 0 in Live View: when ISP4 goes off with
     * a mirrored curve there (bit 24), run once more with no profile. */
    if (*(volatile unsigned *)0xc24df5f4u!=1 || (off && !(j->seen&(1u<<24)))) {
        j->handle=j->seen=j->mask=0;
        return config_original(h,p,init,arg);
    }
    j->busy=1;
    barrier();
    if (init || j->handle!=h) {j->handle=h;j->seen=j->mask=0;}
    unsigned epoch=s->epoch,id=s->hue_slot;
    barrier();
    const d4_file *d=!off && id>=3 && id<=4?&s->pipeline->profile[id-3]:0;
    if (!off && j->epoch==epoch && !p[21] && !p[25] && !p[26] && !p[30]) {
        j->busy=0;
        return config_original(h,p,init,arg);
    }
    unsigned mask=prepare4(j,d,p,off || j->epoch!=epoch);
    barrier();
    unsigned rc=config_original(h,j->p,init,arg);
    if (!rc) {
        j->mask=(j->epoch==epoch?j->mask:0)|mask;
        j->epoch=epoch;
    } else j->seen=j->mask=0;
    barrier();
    j->busy=0;
    return rc;
}

/* At the original G call site only. Reuse ten words on a sparse refresh,
 * without replaying the other 156 bytes of the Picture Control. */
__attribute__((used,noinline)) static void direct_g(unsigned h,param const *p) {
    if (p[21]) {
        ((void (*)(unsigned,param))0x100e279b)(h,p[21]);
        return;
    }
    state_t *s=state();
    if (!s || !s->pipeline) return;
    unsigned inst=*(volatile uint8_t *)(h+4);
    if (inst>1) return;
    d4_job *j=&s->pipeline->job[inst];
    if (j->busy && j->p==p && j->pending)
        ((void (*)(unsigned,tab))0x10112961)(h,j->pending);
}
__attribute__((naked)) void sd_g_entry(void) {
    __asm__ volatile("mov r0,r4\n mov r1,r5\n bl direct_g\n"
                     "movw ip,#0x1ca1\n movt ip,#0x100e\n bx ip\n");
}
