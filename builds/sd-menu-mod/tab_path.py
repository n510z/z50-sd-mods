"""Full boot and ordinary keys. No injected ARM calls, UI writes or task state changes."""
import record
from key_wait import key_wait
from menu_path import Done,z50_input,HERE,Image,json,sha,EG
def probe(s,report,folder):
    log=dict(sha256=sha(EG.read_bytes()),actions=[],selector=z50_input.selector_state(s))
    sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
    def read(addr):return int.from_bytes(s.remote.memory(addr,4),'little')
    def shot(title):
        src=s.graphics/'gui-latest.ppm'
        Image.open(src).save(HERE/'report'/f'sd-{title}.png')
        print(title,hex(read(0xd0395ee0)),hex(read(0xd0395ee8)),flush=True)
    def key(name,t=5):
        log['actions'].append(z50_input.queue_mcu_key(s.device_options,name))
        if t:
            closing=name=='menu' and read(0xd0395ee0)
            log['actions'][-1]['ack']=key_wait(s,name,s.run_for,minimum=t)
            if closing:
                for _ in range(12):
                    if not read(0xd0395ee0):break
                    s.run_for(1)
                if read(0xd0395ee0):
                    log['actions'].append(z50_input.queue_mcu_key(s.device_options,'menu'))
                    log['actions'][-1]['ack']=key_wait(s,name,s.run_for,minimum=9)
    def stop(name):
        s.run_to(sy[name]&~1,seconds=55)
        log['actions'].append(name)
    try:
        key('menu',8)
        shot('nikon')
        key('left')
        shot('left')
        key('left')
        if not read(0xd0395ee0):key('left')
        assert read(0xd0395ee0)
        shot('tabs')
        key('up',4)
        shot('guides')
        key('right',4)
        shot('focus')
        log['checks']=[]
        def check(tag,expected):
            shot(tag)
            state=read(0xd0395ef4)
            data=s.remote.memory(state+3700,408)
            name=data[392:405].split(bytes(1))[0].decode(errors='replace')
            code=read(state+3816)
            busy=read(state+3820)
            print('selection',tag,name,code,busy,flush=True)
            log['checks'].append([tag,name,code,busy,hex(read(0xd0395ee0)),hex(read(0xc24dfb0c))])
            if expected is not None:assert (name==expected and code==9) if expected else code==0
        for i,(tag,name) in enumerate([('enabled','SPIRAL'),('repeat','SPIRAL'),('mirror-x','SPIRALX'),
                                        ('mirror-y','SPIRALY'),('mirror-xy','SPIRALXY'),('golden-grid','GOLD'),
                                        ('thirds','THIRDS'),('frame','FRAME'),('triangle','TRIANGLE'),('diag','DIAG'),
                                        ('off',''),('gold-again','SPIRAL')]):
            if i>1:key('down',3)
            key('ok',4)
            check(tag,name+'.GDE' if name else '')
        key('left',3)
        check('back','SPIRAL.GDE')
        key('right',3)
        check('reenter','SPIRAL.GDE')
        key('menu',6)
        check('close','SPIRAL.GDE')
        assert not read(0xd0395ee0)
        key('left',9)
        check('second-open','SPIRAL.GDE')
        if not read(0xd0395ee0):
            key('left')
            check('second-open','SPIRAL.GDE')
        assert read(0xd0395ee0)
        key('menu',5)
        key('menu',10)
        check('live','SPIRAL.GDE')
        log['guide_task']=bool(read(read(0xd0395ef4)+3820))
        log['passed']=log['guide_task'] and not read(0xc24dfb0c)
        assert log['passed']
    finally:
        (HERE/'report/tab-path.json').write_text(json.dumps(log,indent=2))
    raise Done()
if __name__=='__main__':
    record.buttons=probe
    try:record.record('keys')
    except Done:pass

