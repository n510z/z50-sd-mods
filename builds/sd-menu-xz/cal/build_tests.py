from pathlib import Path
import sys,hashlib,json
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
c=D/'cal'
o=c/'card/MODS'
menu=(D/'video/MOD03.Z50').read_bytes().rstrip()+b'\r\napp|CALLUT.NKA|CAL LUTS\r\napp|CALPIC.NKA|CAL PHOTO 18\r\napp|CALVID.NKA|CAL VIDEO 1 CLIP\r\n'
(o/'MENU/MOD03.Z50').write_bytes(menu)
names=['OFF']+[r['name'] for r in json.loads((c/'results.json').read_text())['rows'][:17]]
bank='\n'.join('static Row '+kind+'[18]={'+','.join('{"'+label+'","'+(('C'+mode+('%02d.Z3D'%i)) if i else 'OFF')+'",6,0,2}' for i,label in enumerate(names))+'};' for kind,mode in [('stills','P'),('movie','V')])
def add(v,setname,bankname):
 end=v.index('    for(unsigned i=11;i<m[0];i++){')
 tail=v.index('    epoch=EPOCH;initial=',end) if bankname=='movie' else v.index('    if(!orig)',end)
 v=v[:end]+'''    for(unsigned i=11;i<m[0];i++){
        Row *r=(Row*)(m+64+5*i);
        if((r->op==6 || r->op==2 || r->op==3) && matches(r))orig=r;
    }
    for(unsigned i=0;i<LIMIT;i++){
        if(matches(&stills[i]))orig=&stills[i];
        if(matches(&movie[i]))orig=&movie[i];
        SET[i]=&SETBANK[i];
    }
'''.replace('SETBANK',bankname).replace('SET[',setname+'[')+v[tail:]
 return v.replace('static const app_api_t *a;',bank+'\nstatic const app_api_t *a;')
v=add((D/'video/vidlut.c').read_text(),'rows','movie').replace('unsigned *m=0,k=1;','unsigned *m=0;')
v=v.replace('logbuf[3072]','logbuf[12288]').replace('VIDEO LUT V2   /   1 CLIP','CAL VIDEO   /   1 CLIP').replace('XZ / VIDEO LUT 1 CLIP / V2','XZ / CAL VIDEO 1 CLIP / V3')
v=v.replace('static const char *run(void){',(c/'monitor.inc').read_text()+'\nstatic const char *run(void){')
v=v.replace('unsigned next=1,stable_since=start;','unsigned next=1,stable_since=start,phase=0;').replace('                trace(next++);','                trace(next++);phase=0;')
v=v.replace('        a->tk_dly_tsk(20);\n    }\n    return next==LIMIT','''        if(phase<4 && elapsed>=(next-1)*MS+check_at[phase] && elapsed<next*MS && live(h)){
            monitor(next-1,phase,h);
            phase++;
        }
        a->tk_dly_tsk(20);
    }
    return next==LIMIT''')
p=add((D/'diag3/luttest.c').read_text(),'set','stills').replace('unsigned k=1,apps=0;','manual=1;')
p=p[:p.index('        if(!manual){')]+p[p.index('        if(manual){'):]
p=p.replace('AUTO LUT   /   DIAG 3','CAL PHOTO   /   18 JPEG').replace('XZ / DIAG 3 / PHOTO','XZ / CAL PHOTO / V1').replace('THEN OPEN AUTO LUT','THEN OPEN CAL PHOTO').replace('18 SHOTS / JPEG','18 JPEG / MANUAL SHUTTER').replace('MENU TO CANCEL','WAIT FOR EACH PROMPT').replace('logbuf[2048]','logbuf[4096]')
p=p.replace('static int photo(void){','''static void number(unsigned n){
    char tmp[11];unsigned i=0;
    do{tmp[i++]='0'+n%10;n/=10;}while(n);
    while(i && used+1<sizeof logbuf)logbuf[used++]=tmp[--i];
}
static int photo(void){''')
p=p.replace('        if(!line(r->label))return "STOP LOG";','''        append(r->label);append("  MS ");number(z50_ms());
        append(" FX ");number(s[0x1350/4]);append(" EPOCH ");number(epoch);
        vu *d=(vu*)s[0x1334/4];
        if(d){append(" MASK ");number(d[0x66c/4]);append(" SEEN ");number(d[0x664/4]);}
        if(!line(""))return "STOP LOG";''')
for name,v,entry in [('calpic',p,'lut_main'),('calvid',v,'video_main')]:
 f=c/(name+'.c');f.write_text(v)
 gcc.APPS[name]=([f],entry,name.upper(),['-mno-unaligned-access'])
 b,info=gcc.build_app(name)
 (o/'APPS'/(name.upper()+'.NKA')).write_bytes(b)
 print(name,info,hashlib.sha256(b).hexdigest())
