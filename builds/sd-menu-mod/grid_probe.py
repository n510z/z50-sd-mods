"""Call the menu's guide selection on CPU02 and retain the guest exception log."""
from qemu_test import *
from collections import deque
def run():
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        fat(d/'sd.img')
        local=d/EG.name
        shutil.copyfile(EG,local)
        sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
        s=Session('grid',firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env(selector='movie'))
        r=s.remote
        def call(fn,*args):
            return rp.call_on(s,'02',fn&~1,list(args),seconds=16)[0]
        def read(a):return int.from_bytes(r.memory(a,4),'little')
        def hmp(cmd):
            p=r.command('qRcmd,'+cmd.encode().hex())
            while p.startswith('O') and p!='OK':
                print(bytes.fromhex(p[1:]).decode(),flush=True)
                p=r.receive()
            print(cmd,p,flush=True)
        try:
            s.run_to(0x100531bc,seconds=140)
            s.run_for(17)
            m=call(0x10172348,24000,0)
            print('read',call(sy['sd_read_menu'],m),hex(m),flush=True)
            for i in range(11,read(m)):
                q=m+256+i*20
                if r.memory(read(q+4),9)==b'GOLD.GDE\0': break
            else:raise ValueError('gold missing')
            print('apply',hex(q),flush=True)
            for addr in (0xffff0010,0x10):
                print('vector',hex(addr),r.command(f'Z1,{addr:x},4'),flush=True)
            hmp('log int,guest_errors')
            try:
                print('result',hex(call(sy['sd_apply'],q)),flush=True)
                s.run_for(.45)
                state=read(0xd0395ef4)
                print('state',hex(state),read(state+3816),read(state+3820),r.memory(state+4092,9),flush=True)
            finally:
                print('stopped registers',r.registers(),flush=True)
                hmp('log guest_errors')
        finally:
            s.close()
            lines=deque(maxlen=180)
            prev=deque(maxlen=8)
            follow=0
            with (d/'logs/devices.log').open(errors='replace') as f:
                for l in f:
                    if 'exception' in l.lower() and any(x in l.lower() for x in ['abort','undef','fault']):print(l[:100],flush=True)
                    if 'abort' in l.lower() or 'undef' in l.lower():
                        lines.extend(list(prev))
                        follow=23
                    if follow:
                        lines.append(l)
                        follow-=1
                    prev.append(l)
            (HERE/'report/grid-exceptions.txt').write_text(''.join(lines))
if __name__=='__main__':run()

