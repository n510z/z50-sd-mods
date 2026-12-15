/* XN: optional read-only playback companion. No change to capture or system file API. */
#include <stdint.h>
typedef uint32_t U;
typedef unsigned char B;
#define FN(n) __attribute__((noinline,used,section(".xn_" #n)))
#define OK 0x04390080u
#define PATH ((void (*)(U*,const char*))0x102e3643u)
#define OPEN ((U(*)(U*,U,U))0x102e3647u)
#define READ ((U(*)(U*,void*,U,U*))0x102e37b9u)
#define CLOSE ((void(*)(U*))0x102e36d3u)
#define ALLOC ((void*(*)(U,U))0x10172349u)
#define RELEASE ((void(*)(void*))0x1017235bu)
#define CACHE ((void(*)(void*,U))0x101db081u)
#define START ((U(*)(const char*,U,U,U,U))0x102c0bfbu)
#define WORD(b,n) (((U*)(b))[(n)/4])
FN(read) static int first(const char *path, U *buf){
 U f[12],got=0;
 for(unsigned i=0;i<12;i++)f[i]=0;
 PATH(f,path);
 if(OPEN(f,0,0)!=OK)return 0;
 CACHE(buf,1024);
 U r=READ(f,buf,1024,&got);
 CLOSE(f);
 return r==OK && got==1024;
}
FN(name) static int make(const U *buf,char *out){
 // A Z50 clip is identified by its first KiB, including the track geometry,
 // movie clock, length, SPS/PPS and the first variable sample sizes.
 U w=buf[58],h=buf[59];
 if(!((w==0xf && h==0xa)||(w==0x10 && h==9)))return 0;
 U hash=2166136261u;
 for(U i=0;i<1024;i++)hash=(hash^((const B*)buf)[i])*16777619u;
 for(U i=0;i<8;i++){
  U n=hash&15;hash>>=4;
  out[18-i]=(char)(n<10?48+n:55+n);
 }
 return 1;
}
FN(check) static int valid(U *a,U *b){
 return a[1]==0x70797466 && b[1]==a[1] && a[7]==0x766f6f6d && b[7]==a[7] &&
 a[58]==b[58] && a[59]==b[59] && a[11]==b[11] && a[13]==b[13] && a[14]==b[14];
}
FN(select) static int choose(const char *path,char *out){
 U *base=ALLOC(2112,0);
 if(!base)return 0;
 U *a=(U*)(((U)base+63)&~63u),*b=a+256;
 int ok=first(path,a) && make(a,out) && first(out,b) && valid(a,b);
 RELEASE(base);
 return ok;
}
FN(start) U route(const char *path,U a,U b,U c,U e){
 char alt[32];
 if(path && a && b && c && path[0]=='A' && path[1]==':' && (path[2]==92||path[2]=='/') &&
   path[3]=='D' && path[4]=='C' && path[5]=='I' && path[6]=='M'){
   for(U i=0;i<32;i++)alt[i]=("A:\\Z50PLAY\\00000000.MOV\0\0\0\0\0\0\0\0")[i];
   if(choose(path,alt))path=alt;
 }
 return START(path,a,b,c,e);
}
