/* Only for the Z50 SD MOD laboratory QEMU. The source is already developed RGB.
 * Compose the selected NKC tone curve with the inverse stock response.
 * The recorder never reads the display assist flag. */
#include "stock_view.h"
static cube_t *mod_log_cube(unsigned state)
{
    uint16_t curve[205];
    unsigned flag=rec_read(state+8);
    if (flag!=5 && flag!=6) return NULL;
    unsigned p=state+16+((flag-1)&1)*1252;
    if (rec_read(p)!=0x31434b4e) return NULL;
    cpu_physical_memory_read(p+16,curve,sizeof(curve));
    if (curve[0] || curve[204]!=29271) return NULL;
    for (unsigned i=1;i<=204;i++) if (curve[i]<curve[i-1]) return NULL;
    unsigned map[33];
    for (unsigned i=0,k=1;i<=32;i++) {
        unsigned x=(i*29271+16)/32;
        while (k<204 && mod_stock[k]<x) ++k;
        unsigned span=mod_stock[k]-mod_stock[k-1];
        unsigned y=curve[k-1];
        if (span) y+=((x-mod_stock[k-1])*(curve[k]-curve[k-1])+span/2)/span;
        map[i]=(65535*y+14635)/29271;
    }
    size_t size=32+33*33*33*12;
    cube_t *cube=g_malloc0(size+4);
    cube->magic=0x3144335a;
    cube->n=33;
    for (int i=0;i<3;i++) cube->hi[i]=65535;
    for (unsigned i=0;i<33*33*33;i++) {
        cube->rgb[i][0]=map[i%33];
        cube->rgb[i][1]=map[(i/33)%33];
        cube->rgb[i][2]=map[i/1089];
    }
    uint32_t crc=rec_crc((uint8_t *)cube,size);
    memcpy((uint8_t *)cube+size,&crc,4);
    return cube;
}
static const cube_t *mod_monitor(void)
{
    static cube_t *cached;
    static uint32_t last_ptr,last_crc,last_mode;
    uint32_t state=rec_read(0xd0395ef4);
    if (rec_read(0xd0395ef0)!=0x314d4453 || (state&3) || state<0xc0000000 ||
        state>0xdfffe000 || rec_read(state)!=0x314d4453) return NULL;
    uint32_t mode=rec_read(state+8),ptr=rec_read(state+2676),crc,len=0;
    if (mode==5 || mode==6) {
        if (rec_read(0xc24df5f4)!=1) return NULL;
        uint32_t assist=rec_read(state+12);
        uint8_t data[410];
        ptr=state+16+((mode-1)&1)*1252;
        cpu_physical_memory_read(ptr+16,data,sizeof(data));
        crc=rec_crc(data,sizeof(data));
        static uint32_t previous;
        if (previous!=(mode*2+assist)) {
            fprintf(stderr,"Z50_MOD_LOG_DISPLAY assist=%u curve=%08x\n",assist,crc);
            previous=mode*2+assist;
        }
        /* Before quantization, the display-only inverse returns stock RGB. */
        if (assist) return NULL;
    } else {
        if ((ptr&3) || ptr<0xc0000000 || ptr>0xdfffffdc) return NULL;
        unsigned n=rec_read(ptr+4);
        if (n<2 || n>65) return NULL;
        len=36+n*n*n*12;
        if (len>0xe0000000u-ptr) return NULL;
        crc=rec_read(ptr+len-4);
    }
    if (cached && ptr==last_ptr && crc==last_crc && mode==last_mode) return cached;
    g_free(cached);
    cached=NULL;
    if (len) {
        cached=g_malloc(len);
        cpu_physical_memory_read(ptr,cached,len);
        if (!valid_header(cached) || rec_crc((uint8_t *)cached,len-4)!=crc) {
            g_free(cached);cached=NULL;return NULL;
        }
    } else cached=mod_log_cube(state);
    last_ptr=ptr;last_crc=crc;last_mode=mode;
    return cached;
}

