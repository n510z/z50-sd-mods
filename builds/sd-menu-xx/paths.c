/* Only the two mod-side file interfaces use these wrappers.
 * The native file context stores a pointer, not a copy. Keep the caller's
 * 8.3 name intact. Expand it on each stack only while open/close needs it. */
typedef unsigned U;
typedef struct {const char *name; U rest[11];} File;
typedef U (*Open)(File*,U,U);
typedef U (*Close)(File*);
typedef U (*List)(const char*,U,void*);
static int eq(const char *a,const char *b){
 while(*a && *a==*b){a++;b++;}
 return *a==*b;
}
static int prefix(const char *a,const char *b){
 while(*b)if(*a++!=*b++)return 0;
 return 1;
}
__attribute__((section(".entry"))) U list_mod(const char *folder,U mask,void *cb){
 // Dendy retains its short, virtual A:\NES\ prefix in game names.
 if(eq(folder,"A:\\NES\\")) folder="A:\\MODS\\NES\\";
 return ((List)0x102e38bb)(folder,mask,cb);
}
static const char groups[][13]={
 "Z50MENU","Z3DLUTS","D4PLUTS","H32LUTS","NKCLUTS","NKAAPPS",
 "GDEGUIDES","NESNES","CFGCONFIG","LABCONFIG","ON CONFIG",
 "LOGLOGS","TXTLOGS","R16TOOLS","SAVNES"
};
static const char *expand(const char *orig,char *buf){
 if(!orig || !prefix(orig,"A:\\"))return orig;
 const char *p=orig+3;
 if(prefix(p,"NES\\"))p+=4;
 const char *dot=0;
 U n=0;
 for(;n<13 && p[n];n++){
  char v=p[n];
  if(v=='.'){
   if(dot || !n || n>8)return orig;
   dot=p+n;
  }else if(v=='\\'||v=='/'||v==':')return orig;
 }
 if(!dot || n>12 || p+n-dot<3 || p+n-dot>4)return orig;
 const char *ext=dot+1;
 const char *dir=0;
 for(U j=0;j<sizeof groups/sizeof groups[0];j++){
  const char *s=groups[j];
  if(s[0]==ext[0] && s[1]==ext[1] && (s[2]==ext[2] || (s[2]==' '&&!ext[2]))){dir=s+3;break;}
 }
 if(!dir)return orig;
 char *out=buf;
 const char *q="A:\\MODS\\";
 while(*q)*out++=*q++;
 while(*dir)*out++=*dir++;
 *out++='\\';
 do{*out++=*p;}while(*p++);
 return buf;
}
U open_mod(File *f,U mode,U arg){
 char buf[40];const char *orig=f->name;
 f->name=expand(orig,buf);
 U status=((Open)0x102e3647)(f,mode,arg);
 f->name=orig;
 return status;
}
U close_mod(File *f){
 char buf[40];const char *orig=f->name;
 f->name=expand(orig,buf);
 U status=((Close)0x102e36d3)(f);
 f->name=orig;
 return status;
}
