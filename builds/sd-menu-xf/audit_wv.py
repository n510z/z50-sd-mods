"""Compare PC results against files read from the camera, including expected 29.97p PCM quantization."""
from pathlib import Path
import sys,hashlib,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'s174-tools'))
from s204_guard import expected_pcm
from s229_planes import slots
from s228_wide import plan
from s208_wi import lc
ev=D.parents[1]/'emulator/reports/s239-evidence'
def read(p):return json.loads(p.read_bytes())
audit={}
for k in ['wv-og30','wv-og30-long','nr30','nr30-ready','20261215-233817-653912-wide']:
 folder=ev/k
 def data(n):return read(folder/(n+'.json'))
 r=data('decoded')
 meta=data('transfer')
 with (folder/'camera.mov').open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==meta['sha256']
 assert r['decoded'] and r['all_pts'] and r['channels']==2 and r['rate_hz']==48000 and data('geometry')['geometry_equal']
 if k.startswith('wv-'):
    assert r['samples']==expected_pcm(r['frames']) and r['rate']=='30000/1001'
    assert all(data('initial')[key]==data('restored')[key] for key in ('gate','prm','tg','app','ring','size'))
    out=data('take')
    rows=out['rows']
    assert out['start']==out['stop']=='0x2001' and not out.get('abort')
 else:
    if k.startswith('nr'):assert data('nr-before')==data('nr-after')
    else:assert data('verified')==r and r['frames']==150
    assert data('recheck')['restored'] and r['delta']==0
    out=data('outcome')
    rows=out['telemetry_data']['rows']
    if k=='nr30-ready':
        assert data('firmware')['firmware']=='WV'
        measured=slots(plan('4096s'),data('expanded')['pools']['45'][1:3],data('during'))
        (D/'report/wide-slots.json').write_text(json.dumps(measured,indent=2))
 meta['bytes']=meta.pop('size')
 audit[k]=dict(**meta,**r,abort=out.get('abort'),max_pending=max(row[1]['pending'] for row in rows),max_depth=max(row[1]['depth'] for row in rows))
print([(k,v['frames'],v['max_pending'],v['max_depth']) for k,v in audit.items()])
(D/'report/wv.json').write_text(json.dumps(audit,indent=2))

