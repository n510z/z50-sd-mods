// P25 on DSC_0172 sometimes lags behind HS. Recurring all-zero register
// reads are inconclusive. Do not use that pattern as an acknowledgement.
// Re-send only prepared resident RGB tables at staggered offsets in REC.
static unsigned rgb_tick,rgb_sent,rgb_seen;
static void repeat_rgb(unsigned h,unsigned age){
    static const unsigned short at[]={50,170,239,323,465,542,621,708,864,958};
    if(rgb_tick>=sizeof(at)/sizeof(at[0]) || age<at[rgb_tick])return;
    if(!PREP || !live(h) || !applied(fx&~64u))return;
    vu *p=d+0x674/4;
    vu *rgb=(vu*)p[25];
    // Only the current job's own table vector and resident curve banks.
    if((unsigned)rgb!=(unsigned)d+0x748u)return;
    unsigned mask=0,expect=0,refs[6];
    for(unsigned i=0;i<6;i++){
        unsigned r=rgb[i];refs[i]=r;
        if(!r)continue;
        if((r&3) || r<(unsigned)d+0x890u || r+132>(unsigned)d+0x2690u)return;
        mask|=1u<<i;
        if(i==1)expect=REG32(r+64);
    }
    if((mask&42)!=42 || !live(h) || !applied(fx&~64u))return;
    while(rgb_tick<sizeof(at)/sizeof(at[0]) && age>=at[rgb_tick])rgb_tick++;
    GROUP(0x100e26bd)(h,(unsigned)refs);
    __asm__ volatile("dmb ish":::"memory");
    rgb_sent++;
    if(expect && active(h) && REG32(0x20384a74u+64)==expect)rgb_seen++;
}
