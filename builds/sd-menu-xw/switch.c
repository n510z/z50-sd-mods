typedef unsigned U;
typedef volatile U V;
typedef unsigned char Byte;
#define REG(a) (*(V *)(a))
#define BYTE(a) (*(volatile Byte *)(a))
#define P(i) (*((V *const *)0x11e192a8)[i])
#define STATE() ((V *(*)(void))0x11e19671)()
#define OLD(s) ((U (*)(V *))0x11e1bbfd)(s)
#define MOVIE REG(0xc24df5f4)
#define ID 0x3154474fu
#define WV 0x33475657u
#define TALL 0x3532474fu
#define WIDE 0x39303457u
#define PRM 0x314d5250u
#define GUARD 0x52353247u
#define WREG REG(0xd038eae8)
#define PARAM REG(0xd038c000)
#define MODE(i) REG(0xc24e96fc+4*(i))
#define BARRIER() __asm__ volatile("dmb ish":::"memory")
// XW: two WIDE profiles share the 4096x2304 movie geometry.
// 5 = whole 3:2 sensor squeezed into 16:9 (MOV display width 3456, PAR 27/32),
// 6 = centred 16:9 crop with square pixels (WI AFN source height 2243).
#define W(t) ((t)==5 || (t)==6)
// Last five words of existing SD state. USB page 15 reads first four.
// The worker owns one phase at a time. High 16 bits distinguish reselections,
// even OG25 -> WIDE -> OG25, bits 14:12 and 7:0 count polls; bit 15 is a valid sample.
#define TARGET s[0x168c/4]
#define DETAIL s[0x1690/4]
#define SERIAL s[0x1694/4]
#define PHASE s[0x1698/4]
#define REPEAT s[0x169c/4]
#define PROFILE s[0xa9c/4]
#define ENABLED s[0xa98/4]
enum {MID=0x100,FINAL=0x200,FAILED=0x300,LOCK=0x400,DRAIN=0x500};
static int claim(V *s,U from,U to){
 return __atomic_compare_exchange_n(&PHASE,&from,to,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
static U precheck(U op){return ((U(*)(U))0x11e1bb15)(op);}
static int restoring(void){return BYTE(0xc18c0609)||P(15)==GUARD||PARAM==PRM;}
U reserve(U op,V *s,U t){
 U old=0;
 if(s){
  old=PHASE;
  if((old&0xf00)==LOCK || !claim(s,old,LOCK)) return -39;
 }
 U rc=precheck(op);
 // STOP can clear REC before the native teardown restores the geometry.
 // Keep the previous flags untouched until that teardown has finished.
 if(rc && s && op<2 && MOVIE==1 && P(0)==ID && TARGET && ENABLED
       && !P(8) && !P(9) && restoring()){
   TARGET=t; SERIAL++; DETAIL=1;
   BARRIER(); PHASE=(SERIAL<<16)|DRAIN;
   return 1;
 }
 if(s && !rc)REPEAT=!old && TARGET==t;
 if(s && rc){BARRIER();PHASE=old;}
 return rc;
}
static U send_first(V *s,U target){
 DETAIL=0;
 V *q=(V*)0xd0395ed0;
 q[0]=1; q[1]=target==2?4:5; q[2]=0;
 BARRIER();
 U rc=((U(*)(U,V*,U))0x1041e109)(0xc1834f78,q,3);
 BARRIER(); PHASE=(SERIAL<<16)|MID;
 return rc;
}
static int selected(V *s,U t){
 return ENABLED && (t==2 || t==3 || W(t)) && PROFILE==(t==2?2:3)
   && MOVIE==1 && P(0)==ID && P(2)==(t==2?0:TALL) && WREG==(W(t)?WIDE:0);
}
static const Byte pools[]={4,5,6,7,20,21,26,27};
static const U expected[3][8]={
 {0xefc2c000,0x8af00000,0xbb4e8000,0x305e8000,0xef194000,0xede3b000,0x1359000,0x220b000},
 {0xf236ac00,0x8af00000,0xb987d000,0x2e97d000,0xf1c5ac00,0xede3b000,0x3e1fc00,0x220b000},
 {0xb0364000,0x8af00000,0xb8821000,0x25464000,0xf1c5ac00,0xede3b000,0x3e1fc00,0x2d9c000}
};
static const Byte busy[]={8,9,16,17,18,19,22,23,24,25};
static U idle(void){
 if(restoring()) return 1;
 for(U i=0;i<sizeof busy;i++) if(P(busy[i]))return 32+busy[i];
 return 0;
}
// Read the real layout; the allocator alone owns the map tag. It can stay
// WV while FHD is live. In UHD the tag and all eight pool fields must agree.
static U mismatch(V *s,U t,U final){
 if(!selected(s,t))return 2;
 if(P(1)!=ID)return 3;
 if(MODE(0)!=1+final || MODE(1)!=(t==2?4:5) || MODE(2))return 4;
 if((P(14)&255)!=6-final || BYTE(0xc261ef00)!=2+final)return 5;
 U tag=P(3);
 if(final ? tag!=(t==2?WV:0) : tag && tag!=WV)return 6;
 const U *row=expected[final?(t==2?1:2):0];
 for(U i=0;i<sizeof pools;i++)if(P(pools[i])!=row[i])return 8+i;
 return 0;
}
U begin(V *s,U target){
 TARGET=target; SERIAL++;
 // A repeat can skip rebuilding only a fully confirmed, identical profile.
 if(REPEAT && !mismatch(s,target,1) && !idle()){
   DETAIL=0; BARRIER(); PHASE=0;
   return 0;
 }
 return send_first(s,target);
}
U rate(V *s){
 if(!s)return 0;
 U word=PHASE;
 if(word)return (word&0xf00)==FAILED?31:0;
 U t=TARGET;
 if(t && MOVIE==1 && mismatch(s,t,1))return 31;
 return OLD(s);
}
U tick(V *s){
 if(!s)return 0;
 U word=PHASE, step=word&0xf00;
 if(!word || step==FAILED || step==LOCK)return rate(s);
 BARRIER();
 U t=TARGET, base=word&0xffff0000;
 U n=((word&255)|((word>>4)&0x700))+1;
 U next=base|step|(n&255)|((n&0x700)<<4);
 U why=0;
 if(step!=DRAIN)why=mismatch(s,t,step==FINAL);
 if(!why)why=idle();
 if(n>=1536 || (step==DRAIN && (MOVIE!=1 || P(0)!=ID || P(8) || P(9)))){
   if(claim(s,word,base|FAILED))DETAIL=why?why:62;
   return rate(s);
 }
 // No fixed delay. Two consistent observations on successive worker polls.
 // Never send another command if a newer menu request has taken ownership.
 if(why || !(word&0x8000)){
   if(claim(s,word,next|(why?0:0x8000)))DETAIL=why;
   return 0;
 }
 if(!claim(s,word,LOCK))return rate(s);
 if(step==DRAIN){
   if(idle() || MOVIE!=1 || P(0)!=ID || precheck(t!=2)){
     DETAIL=61; BARRIER(); PHASE=base|FAILED;
   }else{
     WREG=W(t)?WIDE:0;
     PROFILE=t==2?2:3;
     s[1]=0;
     send_first(s,t);
   }
 }else if(mismatch(s,t,step==FINAL) || idle()){
   DETAIL=63; BARRIER(); PHASE=next;
 }else if(step==MID){
   DETAIL=0;
   ((U(*)(void))(t==2?0x10429b8b:0x10429ba1))();
   BARRIER(); PHASE=base|FINAL;
 }else{
   DETAIL=0; BARRIER(); PHASE=0;
 }
 return rate(s);
}
// Reuse the existing 6 ms redraw cadence to advance the transaction even
// between 32/70 ms UI iterations. Only the worker calls tick, never LCD submit.
void poll(U budget,V *s,void (*sleep)(U)){
 while(budget){
   U word=PHASE;
   U dt=budget;
   if(budget>6 && (word ? (word&0xf00)!=FAILED : rate(s)!=0))dt=6;
   sleep(dt);
   budget-=dt;
   if(!budget)break;
   U r=PHASE?tick(s):rate(s);
   if(r)((U(*)(U))0x11e1f9e1)(r);
 }
}
U reject(void){
 V *s=STATE();
 if(!s || MOVIE!=1)return 0;
 if(PHASE)return 1;
 U t=TARGET;
 if(!t)return 0;
 U generation=SERIAL;
 if(mismatch(s,t,1))return 1;
 if(BYTE(0xc1f76f26)!=0 || BYTE(0xc1f76f27)!=(t==2?2:3))return 1;
 if((P(15)==GUARD)!=(PARAM==PRM))return 1;
 if(PARAM==PRM && (t==2 || REG(0xd038cbe0)!=(W(t)?4096:3840) || REG(0xd038cbe4)!=(W(t)?2304:2560)))return 1;
 BARRIER();
 return PHASE || SERIAL!=generation || TARGET!=t;
}
// 0 = not WIDE; 5 = WIDE full sensor (tagged); 6 = WIDE 16:9 crop.
// The allocator tag decides WIDE; the menu target only picks the variant, so a lost
// target keeps the stock XF behaviour (full sensor) and its matching PAR tag.
U wide_kind(void){
 if(WREG!=WIDE)return 0;
 V *s=STATE();
 return s && TARGET==6 ? 6 : 5;
}
