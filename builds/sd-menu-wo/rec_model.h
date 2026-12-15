/* SPDX-License-Identifier: GPL-3.0-or-later
 * Local Z50 emulator only. No physical ISP or register behaviour claimed.
 * Snapshot the committed SD cube in the stopped single-threaded guest at
 * the first frame of each sequence. Never grade cached IIP RAM twice. */
#include <glib/gstdio.h>
#include "nv12.h"
static uint32_t rec_crc(const uint8_t *p, size_t n)
{
    uint32_t c=~0u;
    for (size_t i=0;i<n;i++) {
        c^=p[i];
        for (unsigned j=0;j<8;j++) c=(c>>1)^(0xedb88320u & -(c&1u));
    }
    return ~c;
}
static uint32_t rec_read(uint32_t address)
{
    uint32_t value=0;
    cpu_physical_memory_read(address,&value,4);
    return value;
}
#include "monitor.inc"
static bool rec_filter(uint8_t *buf,unsigned w,unsigned h,unsigned pitch,unsigned frame)
{
    static cube_t *active;
    static uint32_t checksum;
    size_t bytes=(size_t)pitch*h;
    if (!frame) {
        const char *input=getenv("Z50_REC_FIXTURE");
        size_t length=0;
        g_free(active);
        active=NULL;
        if (input && *input) {
            gchar *data=NULL;
            GStatBuf file_info;
            if (g_stat(input,&file_info) || file_info.st_size>3295536 ||
                !g_file_get_contents(input,&data,&length,NULL)) return false;
            active=(cube_t *)data;
        } else if (rec_read(0xd0395ef0)==0x314d4453) {
            uint32_t state=rec_read(0xd0395ef4);
            if ((state&3) || state<0xc0000000 || state>0xdffff000 ||
                rec_read(state)!=0x314d4453) return false;
            if (rec_read(state+8)&4) {
                active=mod_log_cube(state);
                if (!active) return false;
                length=36+33*33*33*12;
            } else {
            uint32_t ptr=rec_read(state+2676);
            if (!ptr) return true;
            if ((ptr&3) || ptr<0xc0000000 || ptr>0xdfffffdc) return false;
            uint32_t n=rec_read(ptr+4);
            if (n<2 || n>65) return false;
            length=36+n*n*n*12;
            if (length>0xe0000000u-ptr) return false;
            active=g_malloc(length);
            cpu_physical_memory_read(ptr,active,length);
            }
        }
        if (active) {
            if (length<36 || !valid_header(active) ||
                length!=36+active->n*active->n*active->n*12) return false;
            memcpy(&checksum,(uint8_t *)active+length-4,4);
            if (checksum!=rec_crc((uint8_t *)active,length-4)) return false;
        }
        fprintf(stderr,"Z50_REC_SELECT source=%s n=%u crc=%08x\n",
                input?"fixture":"ram",active?active->n:0,active?checksum:0);
    }
    if (!active) return true;
    uint8_t *c=buf+bytes;
    const char *capture=getenv("Z50_REC_CAPTURE");
    if (!frame && capture && !g_file_set_contents(capture,(char *)buf,bytes+bytes/2,NULL)) return false;
    unsigned old=buf[0],u=c[0],v=c[1];
    rec_nv12(active,buf,c,w,h,pitch,pitch);
    fprintf(stderr,"Z50_REC_GRADE frame=%u w=%u h=%u stride=%u crc=%08x in=%u/%u/%u out=%u/%u/%u\n",
            frame,w,h,pitch,checksum,old,u,v,buf[0],c[0],c[1]);
    return true;
}

