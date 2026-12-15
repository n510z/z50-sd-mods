static inline __attribute__((always_inline)) V *ctrl(void){
 V *s=SD();
 if (!s || (U)s>0xdfffe960u || s[0x1680/4]!=MAGIC) return 0;
 return s+0x1680/4;
}
