"""Ordinary MENU EXMCU probe on S185. No writes to UI state."""
import record
import json,socket,sys
from pathlib import Path

photo=sys.argv[1:]==['photo']
prefix='photo-' if photo else 'nikon-'
from build import HERE,EG,sha
from qemu_test import z50_input
from PIL import Image
class Done(Exception): pass
def probe(s,report,folder):
    r=s.remote
    sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
    result=dict(sha256=sha(EG.read_bytes()),actions=[])
    def read(a,n=4):return int.from_bytes(r.memory(a,n),'little')
    def image(tag):
        src=s.graphics/'gui-latest.ppm'
        if src.exists():Image.open(src).save(HERE/'report'/(prefix+tag+'.png'))
    def key(k):
        p=z50_input.queue_mcu_key(s.device_options,k)
        result['actions'].append(p)
        print(p,flush=True)
    pts={sy[k]&~1:k for k in ['sd_photo','sd_video','sd_setup','sd_pc_page','sd_menu']}
    def wait(t):
        for a in pts:assert r.command(f'Z1,{a:x},2')=='OK'
        try:
            r.send('c');r.sock.settimeout(t)
            try:p=r.receive()
            except socket.timeout:
                r.sock.sendall(b'\x03');r.sock.settimeout(20);p=r.receive()
            if 'thread:' in p:r.command('Hg'+p.split('thread:')[1].split(';')[0])
            regs=r.registers()
            pc=int(regs['r15'],16)
            name=pts.get(pc)
            print('stop',hex(pc),name,flush=True)
            if name:
                obj=int(regs['r0'],16)
                ctx=read(obj+40) if name!='sd_menu' else 0
                print(hex(obj),hex(ctx),flush=True)
                result['actions'].append([name,hex(obj),hex(ctx)])
            return name
        finally:
            for a in pts:r.command(f'z1,{a:x},2')
    try:
        result['selector']=z50_input.selector_state(s)
        print(result['selector'],flush=True)
        assert result['selector']['setting_158e']==int(not photo)
        image('lv')
        key('menu')
        s.run_for(8)
        for k in (['left','down','right'] if photo else ['left','down','down','right']):
            key(k)
            page=wait(4)
            if page:
                s.run_for(4)
                if page=='sd_video' and k=='right':break
        assert any(isinstance(e,list) and e[0]==('sd_photo' if photo else 'sd_video') for e in result['actions'])
        s.run_for(7)
        image('root')
        print('rows',[read(x+20,2) for x in (0xc187bcf8,0xc187eae8,0xc187d0d8)],flush=True)
        if result['actions']:
            key('up')
            s.run_for(5)
            if photo:
                key('up')
                s.run_for(5)
            key('up')
            s.run_for(6)
            image('last')
            key('up')
            s.run_for(4)
            image('games')
            key('ok')
            selected=wait(18)
            s.run_for(7)
            image('open')
            print('selected',selected,flush=True)
            assert selected=='sd_menu'
            result['request']=hex(read(0xd0395eec))
            key('down')
            s.run_for(4)
            image('scroll')
            key('ok')
            selected=wait(12)
            s.run_for(4)
            image('gameplay')
            result['app_running']=read(0xd0395ee0)
            result['app_status']=hex(read(0xd0395ee8))
            print('app',result['app_running'],result['app_status'],flush=True)
    finally:
        (HERE/'report'/(prefix+'path.json')).write_text(json.dumps(result,indent=2))
    raise Done()
if __name__=='__main__':
    record.buttons=probe
    if photo:
        setup=record.arguments
        def args(*a,**kw):
            return setup(*a,**kw)+['--switch-ms','900000']
        record.arguments=args
    try:record.record('keys')
    except Done:pass
