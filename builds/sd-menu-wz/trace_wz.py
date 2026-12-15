"""Offline WZ replay. No device or card I/O. Run from sd-menu-wz."""
from pathlib import Path
import sys
work=Path(__file__).resolve().parent

from replay import *
from isp import fixture
warm='--warm' in sys.argv

report=dict(sha256=sha(raw),warm=warm,fixture='Unicorn WZ, PC=1, no CFG, synthetic LCD and stock ISP tables. Service counts, not timings.',events={})
event='tile'
def trace(u,a,size,name):
    out=report['events'].setdefault(event,{})
    out[name]=out.get(name,0)+1
    if name=='crc':
        n=u.reg_read(UC_ARM_REG_R1)
        out['crc_bytes']=out.get('crc_bytes',0)+n
    if name=='open':
        p=m.word(u.reg_read(UC_ARM_REG_R0))
        path=bytes(u.mem_read(p,40)).split(b'\0')[0].decode()
        out.setdefault('opened',[]).append(path)
old=Lab.service
def svc(self,u,a,size,name):
    if name in ('open','read','read_handle'):trace(u,a,size,name)
    return old(self,u,a,size,name)
Lab.service=svc
m,_=make(1)
upload,hs,h=fixture(m)
if warm:assert m.parse()>0
initial=upload()[2]
m.word(0xc180afc8,tmp+32)
report['events'].clear()
for name,addr in [('parse',0x11e13b98),('publish',0x11e19b5a),('crc',0x11e197b0),('config',0x100e19f2),('hs_write',0x10112d70)]:
    m.u.hook_add(UC_HOOK_CODE,trace,name,begin=addr,end=addr)
assert click(m)==0
m.word(0xd0395ee4,0)
event='open_picker'
def step(m,n):
    global event
    if m.events and m.events[0]:event='key'+str(n)+'_'+m.events[0]
    m.script(m,n)
m.on_wait=step
assert m.menu(*(['right']*5+['ok']))==0
def diff():
    a=np.frombuffer(bytes(m.u.mem_read(0x20381400,768)),'<u2').reshape(12,32)
    return int((a!=initial[:12]).sum())
report['after_ok']=data(m)
report['changed_hs_words_after_ok']=diff()
event='sparse_config'
upload(0,False,reset=False)
report['changed_hs_words_after_sparse']=diff()
event='full_config'
upload(0,True,reset=False)
report['changed_hs_words_after_full']=diff()
(work/'report'/('wz-warm.json' if warm else 'wz-trace.json')).write_text(json.dumps(report,indent=2))
for name,o in report['events'].items():
    print(name,{k:v for k,v in o.items() if k!='opened'})
print({k:v for k,v in report.items() if k!='events'})



