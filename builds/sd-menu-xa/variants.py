from pathlib import Path
import sys,json
import build_xa as xa
sys.path.insert(0,str(xa.WY))
from replay import *
from isp import fixture
from test_wz import launch,originals
fw=xa.FW.read_bytes()
def trial(label,mode,tag,val,run=0):
 m,mount=make(1)
 m.u.mem_write(0x11e1f410,fw[0x11e1f410-BASE:])
 m.word(state,tag)
 m.word(state+4,val)
 m.word(0xd0395ee0,run)
 m.word(0xc24df5f4,mode)
 m.on_wait=None
 originals(m,'ir')
 jobs=launch(m)
 m.word(0xc24df5f4,1)
 def exists():return bool(m.call(0x11e19670))
 d=dict(label=label,jobs=len(jobs),boot=exists(),tile=click(m),after_tile=exists())
 m.word(REQ,0)
 d.update(menu=list(mount(VIDEO)),after_menu=exists())
 print(d)
 return d
cases=[('normal',1,0,0),('cold_WU',1,0xd55d654c,0x5ddcdd7d),('delayed_movie',0,0,0),('stale_tag',1,0x314d4453,tmp),('ambiguous_L',1,0xd55d654c,tmp),('loader_run',1,0,0,0x314e5552)]
log=[trial(*a) for a in cases]
(xa.HERE/'report/xa-start-variants.json').write_text(json.dumps(log,indent=2))
