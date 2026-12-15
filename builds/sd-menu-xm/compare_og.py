"""Compare OG30 from the same synthetic settings. No camera access."""
import sys,json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xe'))
from test_xe import RecordingLab,setup
report={}
for tag in ('WV','XL','XM'):
 image=(D.parent/f'sd-menu-{tag.lower()}/out/EG1630{tag}.BIN').read_bytes()
 lab=RecordingLab(image)
 setup(lab.c,30)
 rows=[lab.run('4k30',q) for q in range(3)]
 report[tag]={'sha256':hashlib.sha256(image).hexdigest(),'rows':rows}
 print(tag,[(r['verdict'],r.get('native_mode'),r.get('bitrate_max_average_mbps'),r.get('error')) for r in rows])
 assert all(r['verdict']=='unknown_after_start_gate' for r in rows)
for n,x in enumerate(report['XM']['rows']):
 for tag in ['WV','XL']:
  y=report[tag]['rows'][n]
  print(n,tag,[k for k in ('mode_record_hex','encoder_parameters_hex','recordable_ms','files_per_recording','recorder_config_hex') if x[k]!=y[k]])
  if tag=='XL':assert x['encoder_parameters_hex']==y['encoder_parameters_hex'] and x['mode_record_hex']==y['mode_record_hex']
(D/'report/compare-og.json').write_text(json.dumps(report,indent=2))
