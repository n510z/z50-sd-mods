import record
from menu_path import Done,z50_input,HERE,Image
import socket,json
def trace(s,report,folder):
    r=s.remote
    def value(addr,n=4):return int.from_bytes(r.memory(addr,n),'little')
    out=[]
    def wait():
        r.send('c')
        r.sock.settimeout(2.3)
        try:p=r.receive()
        except socket.timeout:
            r.sock.sendall(b'\x03')
            r.sock.settimeout(30)
            p=r.receive()
        if 'thread:' in p:r.command('Hg'+p.split('thread:')[1].split(';')[0])
        v=r.registers()
        return [int(v[k],16) for k in ('r15','r0','r1','r4','r7','r14')]
    for i,key in enumerate(['menu','left','left','down','down','left','up','up','up','down','right','i']):
        z50_input.queue_mcu_key(s.device_options,key)
        if i:
            for _ in range(5):
                assert r.command('Z1,103844a4,2')=='OK'
                pc,obj,one,ev,seven,lr=wait()
                r.command('z1,103844a4,2')
                if pc!=0x103844a4:break
                x=[i,key,hex(ev),hex(obj),hex(value(obj)) if obj else 0,hex(lr),hex(value(0xc25565e8,8)),hex(value(0xc182c574,1))]
                print(x,flush=True)
                out.append(x)
                s.run_for(.11)
        s.run_for(3 if i else 7)
        Image.open(s.graphics/'gui-latest.ppm').save(HERE/'report'/f'keytrace{i}.png')
        (HERE/'report/keytrace.json').write_text(json.dumps(out,indent=2))
    raise Done()
record.buttons=trace
try:record.record('keys')
except Done:pass

