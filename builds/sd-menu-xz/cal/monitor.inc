// Record both banks throughout a segment, not just the first 16 words.
// Hash aligned readbacks. These are diagnostic witnesses, not frame pixels.
static const unsigned check_at[4]={120,420,1400,2600};
static unsigned witness(unsigned base,unsigned n){
    unsigned x=2166136261u;
    for(unsigned j=0;j<n;j++)x=(x^REG32(0x20380000+base+j*4))*16777619u;
    return x;
}
static void monitor(unsigned idx,unsigned phase,unsigned h){
    static const unsigned off[]={0x49f0,0x4a74,0x4afc,0x4b80,0x4c08,0x4c8c};
    if(!live(h))return;
    unsigned rgb[2]={0,0};
    for(unsigned i=0;i<6;i++)rgb[i&1]=rgb[i&1]*16777619u^witness(off[i],33);
    append("CHK ");number(idx);append(" ");number(z50_ms()-start);
    append(" RGB ");number(rgb[0]);append("/");number(rgb[1]);
    append(" HS ");number(witness(0x1400,192));append(" M ");number(d[0x66c/4]);
    // During REC XZ may prepare a job before Nikon latches its curve bank.
    // Re-submit the same profile on two later frames. Never rewrite the
    // resident profile or change movie state. Leave the last 2.5s stable.
    if(idx && phase<2 && live(h) && (z50_ms()-start-idx*MS)<850){
        unsigned e=fx&~64u;
        publish(e);
        int ok=applied(e)||recording_pass(h,e);
        append(ok?" AGAIN OK":" AGAIN MISS");
    }
    append("\r\n");
}
