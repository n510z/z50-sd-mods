/* SPDX-License-Identifier: GPL-3.0-or-later
 * Experimental C2.60 relative hue transform for the original IMP upload.
 * Identity and incomplete banks keep the Nikon path. Never manufacture
 * a missing source pointer or write an extra bank. No IRQ file accesses.
 * Z30 sector ordering is a working hypothesis, not a Z50 measurement. */
typedef struct {
    unsigned magic, cube_crc;
    int16_t row[6][32];
    unsigned crc;
} h32_t;
_Static_assert(sizeof(h32_t)==396,"H32 file size");
static unsigned sector_install(state_t *s,const cube_t *cube,const char *name) {
    if (!s->hue_enabled || !cube || !valid_file(name,".Z3D")) return 0;
    char path[16]="A:\\";
    unsigned i=0;
    while (name[i]!='.') { path[3+i]=name[i]; i++; }
    if (s->direct_on) {
        copy_field(path+3+i,".D4P",5);
        unsigned end=sizeof(cube_t)+12*cube->n*cube->n*cube->n;
        return direct_load(s,path,*(const unsigned *)((const uint8_t *)cube+end));
    }
    copy_field(path+3+i,".H32",5);
    uint8_t *mem=API->malloc(512,0);
    if (!mem) return 0;
    h32_t *t=(void *)(((unsigned)mem+31u)&~31u);
    unsigned n=cube->n;
    unsigned size=sizeof(cube_t)+12*n*n*n;
    unsigned id=0;
    if (read_sd(path,t,sizeof(*t)+1)==sizeof(*t) &&
        t->magic==0x31323348u && t->cube_crc==*(const unsigned *)((const uint8_t *)cube+size)
        && t->crc==crc3((const uint8_t *)t,sizeof(*t)-4)) {
        for (unsigned k=0;k<6;k++) for (unsigned j=0;j<32;j++) {
            int x=t->row[k][j];
            if (x>1024 || x< -1024 || (k==2 && x!= -t->row[1][j]) ||
                (k==3 && x!=t->row[0][j])) goto end;
        }
        unsigned b=s->hue_slot&1;
        API->memcpy(s->sectors[b],t->row,sizeof t->row);
        id=b+1;
    }
end:
    API->free(mem);
    return id;
}
static int effects_choose(state_t *s,const cube_t *cube,const char *name) {
    unsigned id=sector_install(s,cube,name);
    /* Commit only a matched pair in video mode. Failed reads keep the
     * previously active curve, cube and ISP bank together. */
    if (cube && s->hue_enabled && !id && API->settings_get(MODE)==1) return 0;
    barrier();
    s->hue_slot=0;
    barrier();
    s->hue_applied[0]=s->hue_applied[1]=0;
    barrier();
    s->hue_slot=id;
    barrier();
    s->epoch++;
    return 1;
}
static int sign12(unsigned x) { return (int)((x&4095u)^2048u)-2048; }
static int sat12(int x) {return x < -2048 ? -2048 : x>2047 ? 2047 : x;}
typedef void (*row_write_fn)(unsigned,unsigned,const uint16_t *);
#define ROW_WRITE ((row_write_fn)0x10112d71u)
/* Called only if P+0x68 is non-null. Preserve the original 22-slot order.
 * Compute each 32-value row on the stack, in aligned 32-bit pairs. */
__attribute__((noinline,used)) void sd_hue(unsigned handle,const uint16_t *const *stock_rows) {
    state_t *s=state();
    unsigned id=s?s->hue_slot:0;
    barrier();
    if (id>2 || *(volatile unsigned *)0xc24df5f4u!=1 ||
        *(volatile uint8_t *)(handle+4)>1) id=0;
    unsigned enabled=0;
    if (id) {
        enabled=3;
        for (unsigned i=0;i<12;i++)
            if (!stock_rows[i]) enabled&=~(1u<<(i&1));
    }
    for (unsigned i=0;i<22;i++) {
        const uint16_t *orig=stock_rows[i];
        if (!orig) continue;
        unsigned bank=i&1;
        if (i>=12 || !(enabled&(1u<<bank))) {
            ROW_WRITE(handle,i,orig);
            continue;
        }
        unsigned row=i>>1;
        const int16_t (*q)[32]=s->sectors[id-1];
        const uint16_t *x=stock_rows[bank+(row&1)*2];
        const uint16_t *y=stock_rows[bank+(row&1)*2+4];
        _Alignas(4) uint16_t buf[32];
        for (unsigned j=0;j<32;j++) {
            int val=(q[row&~1u][j]*sign12(x[j])+q[row|1][j]*sign12(y[j])+128)>>8;
            if (row>=4) val+=sign12(orig[j]);
            buf[j]=(orig[j]&0xf000u)|(sat12(val)&4095u);
        }
        ROW_WRITE(handle,i,buf);
    }
    /* Report an upload, not a successful capture. Stop the LCD preview
     * when an active bank has been sent, to avoid applying the LUT twice. */
    if (enabled && s->hue_slot==id) {
        unsigned inst=*(volatile uint8_t *)(handle+4);
        if (inst<2) s->hue_applied[inst]=enabled;
    }
}
/* Enter at the existing non-null loop with r4=handle and r8=rows.
 * Resume with the loop counter exhausted. r4..r11 remain callee-saved. */
__attribute__((naked)) void sd_hue_entry(void) {
    __asm__ volatile("mov r0,r4\n mov r1,r8\n bl sd_hue\n movs r6,#22\n"
                     "movw ip,#0x1cfb\n movt ip,#0x100e\n bx ip\n");
}
