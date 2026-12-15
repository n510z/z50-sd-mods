"""WV S136 mode control via USB, stock pools, no patched firmware bytes."""
from pathlib import Path
import time,sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'s174-tools'))
from s208_wi import camera,reporter,lc,c2,storage,handles,download,pack,wait_idle,require
from s230_record import check_wt,identify,movie_events,sample,verdict
from s206_verify import check
from s204_guard import expected_pcm
from s212_mov import dimensions
REQ=0xd0395ec0
MAGIC=0x3154474f
APP,SIZE=0xd1f0,0xd0a0
def gate30(folder,seconds=6):
    require(3<=seconds<=12,'3..12 s')
    save=reporter(folder)
    stats={}
    with camera() as cam:
        c=lc.Cam(cam)
        info=cam.device_info()
        require(info["model"].strip()=="Z 50" and info["version"]=="V2.60" and c.prop(0x5001)>=40
             and c.identity()==dict(version=148,movie_gate=1) and not c2.HOLD.exists() and not lc.load_state()["applied"]
             and storage(cam)[0]["free"]>4000000000 and identify(c)=="WV",'WV camera preflight')
        check_wt(c)
        old=c.words(REQ,2)
        def snapshot():
            return dict(battery=c.prop(0x5001),size=c.prop(SIZE),app=c.prop(APP),gate=c.words(REQ,2),
                    tg=c.word(0x2006123c),state=lc.preview_state(c),prm=c.word(lc.P),ring=c.word(0x100ae42c))
        init=snapshot()
        save('initial',init)
        require(old[0]==old[1]!=MAGIC and init['tg']==3174 and init['ring']==0x213cb929 and init['prm']!=lc.P_MAGIC,'nonstandard initial mode')
        prev=handles(cam)
        def switch(n):
            wait_idle(c)
            c.set_prop(SIZE,n)
            time.sleep(3)
            wait_idle(c)
            require(c.prop(SIZE)==n and not c.word(0xc24dfb0c),'mode change')
        touched=False
        try:
            c.set_prop(APP,1)
            switch(7)
            require(c.words(REQ,2)==old,'gate changed')
            touched=True
            c.write(REQ,pack(MAGIC))
            switch(0)
            lc.wait_preview(c)
            live=snapshot()
            save('gate',live)
            require(live['tg']==3780 and live['gate']==[MAGIC,MAGIC] and live['battery']>=40 and c.prop(0xd0a4)==0,'OG30 not ready')
            save('events-before',movie_events(c))
            rows=stats['rows']=[]
            try:
                code=cam.send(0x920a)[0]
                stats['start']=hex(code)
                t=time.monotonic()
                while time.monotonic()-t<seconds:
                    rows.append(sample(c,t))
                    reason=verdict(rows)
                    if reason or (code!=0x2001 and rows[-1][0]>1):
                        stats['abort']=reason or 'ambiguous start'
                        break
                    time.sleep(.42)
            finally:
                if c.word(0xc1816a40)==1:
                    stats['stop']=hex(cam.send(0x920b)[0])
                wait_idle(c)
                lc.wait_preview(c,12)
                stats['events']=movie_events(c)
                save('take',stats)
        finally:
            wait_idle(c)
            if touched:
                c.write(REQ,pack(old[0]))
                require(c.word(REQ)==old[0],'request restore')
                if c.prop(SIZE)!=7:switch(7)
            if c.prop(SIZE)!=init['size']:switch(init['size'])
            if c.prop(APP)!=init['app']:c.set_prop(APP,init['app'])
            lc.wait_preview(c,12)
            after=snapshot()
            save('restored',after)
            require(all(init[k]==after[k] for k in ('size','app','gate','tg','prm','ring')),'restore')
    path=download(folder,prev,save)
    save('geometry',dimensions(path))
    r=check(path,expected_size=(3216,2160))
    print(r)
    save('decoded',r)
    require(stats.get('start')==stats.get('stop')=='0x2001' and not stats.get('abort')
            and r['rate']=='30000/1001' and r['duration']>=seconds-.15 and r['samples']==expected_pcm(r['frames']) and r['channels']==2 and r['rate_hz']==48000,'short or aborted OG30')
    save('verified',r)
if __name__=='__main__':gate30(Path(sys.argv[1]),int(sys.argv[2]))
