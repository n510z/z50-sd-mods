/* SPDX-License-Identifier: GPL-3.0-or-later
 * Only the single SD menu task owns the cube. It never runs in an ISR.
 * Old object is retained on errors. No references from the 1D hooks. */
static unsigned crc3(const uint8_t *p,unsigned len) {
    unsigned crc=~0u;
    for (unsigned i=0;i<len;i++) {
        crc^=p[i];
        for (unsigned bit=0;bit<8;bit++) crc=(crc>>1)^(0xedb88320u & -(crc&1u));
    }
    return ~crc;
}
static int read_chunk(z50_file_t *f,void *data,unsigned len) {
    unsigned got=0;
    API->cache_clean_inval(data,len);
    unsigned rc=((unsigned (*)(void*,void*,unsigned,unsigned*))0x102e37b9)(f,data,len,&got);
    return rc==Z50_FILE_OK && got<=len?(int)got:-1;
}
static int load3(state_t *s,const char *name,const char *path) {
    cube_t *next=0;
    if (!equal(name,"OFF")) {
        z50_file_t f;
        if (!z50_open_read(API,&f,path)) return -50;
        cube_t *head=API->malloc(64,0);
        int rc=-51;
        if (head && read_chunk(&f,head,32)==32 && valid_header(head)) {
            unsigned n=head->n,size=32+n*n*n*12;
            next=API->malloc(size+64,0);
            if (next) {
                unsigned pos=32;
                API->memcpy(next,head,32);
                uint8_t *bytes=(uint8_t *)next;
                while (pos<size+4 && !*API->stop_request) {
                    unsigned want=size+4-pos;
                    if (want>16384) want=16384;
                    if (read_chunk(&f,bytes+pos,want)!=(int)want) break;
                    pos+=want;
                }
                if (pos==size+4 && read_chunk(&f,head,1)==0 &&
                    crc3(bytes,size)==*(uint32_t *)(bytes+size)) rc=0;
            } else rc=-20;
        }
        if (head) API->free(head);
        API->file_close(&f);
        if (rc) { if (next) API->free(next); return rc; }
    }
    if (s==state() && !effects_choose(s,next,name)) {
        if (next) API->free(next);
        return -67;
    }
    cube_t *old=s->cube;
    barrier();
    s->cube=next;
    barrier();
    unsigned i=0;
    do { s->cube_name[i]=name[i]; } while (name[i++]);
    if (old) API->free(old);
    return 0;
}
__attribute__((noinline)) int sd_rgb16(uint16_t *pixels,unsigned count) {
    state_t *s=state();
    if (!s || !s->cube || !pixels || count>16384) return -52;
    render3(s->cube,pixels,count);
    return 0;
}
static int write_chunk(z50_file_t *f,void *buf,unsigned bytes) {
    uint32_t written=0;
    API->cache_clean(buf,bytes);
    API->file_write((int32_t)f->w[2],buf,bytes,&written);
    return written==bytes;
}
/* ZR16, width, height, frame count, followed by interleaved RGB16LE.
 * At most 2 GiB per job. Each row stays in heap memory until written. */
static int grade3(state_t *s) {
    if (!s->cube) return -52;
    z50_file_t in,out;
    if (z50_open_read(API,&out,"A:\\RESULT.R16")) {
        API->file_close(&out);
        return -53;
    }
    if (!z50_open_read(API,&in,"A:\\INPUT.R16")) return -54;
    uint32_t *buf=API->malloc(4096*6+64,0);
    int rc=-55;
    if (!buf || read_chunk(&in,buf,16)!=16 || buf[0]!=0x3631525a) goto done;
    unsigned width=buf[1], height=buf[2], frames=buf[3];
    if (!width || width>4096 || !height || height>4096 || !frames ||
        frames>(0x7fffffffu-16)/(6*width*height)) goto done;
    API->bzero(&out,sizeof out);
    API->file_path(&out,"A:\\RESULT.R16");
    if ((unsigned)API->file_open(&out,0x301,0)!=Z50_FILE_OK) goto done;
    if (!write_chunk(&out,buf,16)) goto close;
    unsigned left=height*frames, lines=4096/width;
    while (left) {
        unsigned rows=left<lines?left:lines, bytes=rows*width*6;
        if (*API->stop_request || (z50_keys(API)&Z50_MENU) ||
            read_chunk(&in,buf,bytes)!=(int)bytes) goto close;
        render3(s->cube,(uint16_t *)buf,width*rows);
        if (!write_chunk(&out,buf,bytes)) goto close;
        left-=rows;
    }
    if (read_chunk(&in,buf,1)==0) rc=0;
close:
    API->file_close(&out);
done:
    if (buf) API->free(buf);
    API->file_close(&in);
    return rc;
}

