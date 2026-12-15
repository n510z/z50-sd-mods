"""Collect only passed runs of the exact artifact. Run with assertions on."""
from pathlib import Path
import json,hashlib,binascii
from collections import Counter
D=Path(__file__).resolve().parent
R=D/'report'
def read(k):return json.loads((R/(k+'.json')).read_bytes())
b=read('build')
fw=(D/'out/EG1630XV.BIN').read_bytes()
assert __debug__ and len(fw)==31457270 and not binascii.crc_hqx(fw,0)
assert hashlib.sha256(fw).hexdigest()==b['sha'] and b'OG30 WAIT' not in fw[-65536:]
for name in ['switch','worker','osd','player','qemu-saved','qemu-photo']:
 assert read(name)['sha256']==b['sha'],name
old=read('control-xu')
assert old['sha256']==b['xu'] and old['runs'][1]['size']==[3840,2160]
sw=read('switch')
assert len(sw['runs'])==37
counts=Counter(x['mode'] for x in sw['runs'])
matrix=Counter((a['mode'],c['mode'],c['q']) for a,c in zip(sw['runs'],sw['runs'][1:28]))
assert len(matrix)==27
seq=sw['trace']
reject=sum(row.get('result')=='rejected' for row in seq)
assert reject==98
ready=read('worker')
assert len(ready['rejected'])==31 and len(ready['timing'])==4
assert read('qemu-saved')['menu_passed'] and read('qemu-photo')['menu_passed']
osd=read('osd')['without_periodic_redraw']['XV']
assert len(osd)==3 and all(r['matches']==12 for r in osd.values())
assert read('player')['tests']==1476 and read('model')['view']==[3840,2160] and len(read('model')['rows'])==51
clips=read('card-clips')
log=dict(sha256=b['sha'],crc16=0,passed=True,camera_tested=False,control_xu_bad_size=old['runs'][1]['size'],modes=counts,transitions_with_quality=len(matrix),gate_rejections=reject,trace_events=len(seq),worker_faults_checked=len(ready['rejected']),model=sw['services'],qemu=read('qemu-saved')['scope'],qemu_photo=True,osd=36,play=1476,clips_before_XV=len(clips),decoded_before_XV=sum(r['checked_frames'] for r in clips),header_mismatch_before_XV=[r['name'] for r in clips if r['decoded']!=r['avc1']])
print(log)
(R/'tests.json').write_text(json.dumps(log,indent=2))
