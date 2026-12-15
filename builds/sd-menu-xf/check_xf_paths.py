"""Read-only offline comparison. Runs actual ARM fragments, not a capture."""
from test_menu_play import D,Test,lab,FRAME,json,struct
from test_xb import RAM,UC_ARM_REG_R5,UC_ARM_REG_R6
from pathlib import Path
from hashlib import sha256
import sys
folder=D/'report/investigate-20261216-000041'
def check(fw,w,h):
 t=Test.__new__(Test)
 from test_xb import Context
 t.c=c=Context(fw)
 c.map(0xc1890928,4)
 c.write(RAM+10,struct.pack('<HH',w,h))
 c.u.reg_write(UC_ARM_REG_R5,RAM)
 t.run(0x100b2e3a,0x100b2ed2)
 r=c.u.reg_read(UC_ARM_REG_R6)
 c.word(0xc1890928,0xeeeeeeee)
 t.run(0x100b2f40,0x100b2f6e,RAM,0)
 return [r,c.u.mem_read(0xc1890928,1)[0]]
results={}
for name in ('WV','WW','XB','XD','XE','XF'):
 fw=(D.parent/('sd-menu-'+name.lower())/'out'/('EG1630'+name+'.BIN')).read_bytes()
 r={'sha256':sha256(fw).hexdigest()}
 results[name]=r
 for w,h in [(3216,2160),(3840,2160),(3840,2560),(1920,1080)]:
  r[f'{w}x{h}']=check(fw,w,h)
 print(name,r,flush=True)
m,mount=lab.prepare(False)
m.files['A:\\MOD01.Z50']=(D/'out/MOD01.Z50').read_bytes()
frame=mount(FRAME)
lab.og(m,{})
rows=[]
for i in [1,0,1,2,1]:
 name,fn=list(frame.items())[i]
 m.call(fn)
 rows.append(dict(name=name,steps=m.sets[-2:],request=hex(m.word(0xd0395ec0)),active=hex(m.word(0xd0395ec4)),og25=hex(m.word(0xd038eae0)),wide=hex(m.word(0xd038eae8))))
print(rows)
results['XF_menu_stub_no_sensor']=rows
headers=json.loads((folder/'headers.json').read_text())
assert all(headers[k]['avcc']==headers['wv-og30-long']['avcc'] for k in ['DSC_0058.MOV','DSC_0063.MOV','wv-og30'])
(folder/'comparison.json').write_text(json.dumps(results,indent=2))
