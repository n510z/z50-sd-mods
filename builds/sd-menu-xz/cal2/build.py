from pathlib import Path
import sys,hashlib,re
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
c=D/'cal2'
(c/'common.h').write_bytes((D/'cal/common.h').read_bytes())
for name,entry in [('callut','cal_main'),('calpic','lut_main'),('calvid','video_main')]:
 v=(D/'cal'/(name+'.c')).read_text(encoding='utf-8-sig')
 if name=='callut':
  v=v.replace("name[1]=mode?'V':'P';","name[0]='Z';name[1]='C';")
 else:
  # Recognize any previous CAL selection for restoration. The sweep uses
  # the same ZC rows as the regular Picture Control picker.
  table=next(line for line in v.splitlines() if line.startswith('static Row stills'))
  common=table.replace('stills[','standard[').replace('"CP','"ZC')
  v=v.replace(table,table+'\n'+common)
  v=v.replace('        rows[i]=&movie[i];','        rows[i]=&standard[i];').replace('        set[i]=&stills[i];','        set[i]=&standard[i];')
  v=v.replace('XZ / CAL PHOTO / V1','XZ / CAL PHOTO / ZC2').replace('XZ / CAL VIDEO 1 CLIP / V3','XZ / CAL VIDEO 1 CLIP / V4')
 if name=='calvid':
  old='''                        if(live(h) && !PREP)REFRESH(s);'''
  assert old in v
  v=v.replace(old,'''                        // On physical XZ PREP stays at 3 during the entire clip.
                        // Rebuild the sparse job on a fresh epoch. The preceding
                        // pass may have seen a competing full Nikon upload.
                        if(!live(h) || applied(e))continue;
                        if(!PREP)REFRESH(s);
                        if(!applied(e) && live(h)){
                            publish(e);
                            if(!applied(e) && PREP)recording_pass(h,e);
                            append("RETRY ");number(next);append(" ");
                            number(j+1);append(applied(e)?" OK\\r\\n":" MISS\\r\\n");
                        }''')
  v=v.replace('for(unsigned j=0;j<12 && !applied(e);j++)','for(unsigned j=0;j<8 && !applied(e);j++)')
  v=v.replace('if(!applied(e))return "ISP NOT APPLIED";','if(!applied(e)){status("MISSED");return "ISP NOT APPLIED";}')
  v=v.replace('if(idx && phase<2 && live(h) && (z50_ms()-start-idx*MS)<850)','if(idx && phase<3 && live(h) && (z50_ms()-start-idx*MS)<930)').replace('120,420,1400,2600','120,390,780,2600').replace('on two later frames','on three later frames').replace('last 2.5s','last 2s')
 f=c/(name+'.c');f.write_text(v)
 gcc.APPS[name]=([f],entry,name.upper(),['-mno-unaligned-access'])
 b,info=gcc.build_app(name)
 (c/'card/MODS/APPS'/(name.upper()+'.NKA')).write_bytes(b)
 print(name,info,hashlib.sha256(b).hexdigest())
