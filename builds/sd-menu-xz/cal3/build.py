from pathlib import Path
import hashlib,sys
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
c=D/'cal3'
v=(D/'cal2/calvid.c').read_text()
v=v.replace('CLIP / V4','CLIP / V5')
# Limit repeat submissions to the first second of a transition. Use the
# stock writer, not a DMA or pipeline restart. No callbacks during idle.
v=v.replace('static const char *run(void){',(c/'retry.inc').read_text()+'\nstatic const char *run(void){')
v=v.replace('trace(next++);phase=0;', 'trace(next++);phase=0;rgb_tick=rgb_sent=rgb_seen=0;')
v=v.replace('        if(phase<4 && elapsed>=', '''        if(next>1 && stable_since<=now && now-stable_since>=400 &&
           h==HANDLE && elapsed>=MS*(next-1) && elapsed<MS*(next-1)+1050)
            repeat_rgb(h,elapsed-MS*(next-1));
        if(phase<4 && elapsed>=''').replace('stable_since<=now && ','')
v=v.replace('            monitor(next-1,phase,h);','''            monitor(next-1,phase,h);
            if(phase==3 && next>1){
                append("RGB RETX ");number(next-1);append(" SENT ");number(rgb_sent);
                append(" READBACK ");number(rgb_seen);append("\\r\\n");
            }''')
v=v.replace('        a->tk_dly_tsk(20);\n    }\n    return next==LIMIT','''        // Vary sampling phase relative to the 25/30 fps cadence.
        unsigned age=elapsed-(next-1)*MS;
        a->tk_dly_tsk(next>1 && age<1050?17u:20u);
    }
    return next==LIMIT''')
f=c/'calvid.c';f.write_text(v)
gcc.APPS['calvid']=([f],'video_main','CALVID',['-mno-unaligned-access'])
b,info=gcc.build_app('calvid')
(c/'card/MODS/APPS/CALVID.NKA').write_bytes(b)
print(info,hashlib.sha256(b).hexdigest())
