from xm import decode_log,D
import json,sys
from pathlib import Path
for arg in sys.argv[1:]:
 p=Path(arg)
 log=decode_log(p.read_bytes())
 dest=D/'report'/(p.stem+'-sd.json')
 dest.write_text(json.dumps(log,indent=2))
 print(dest,log["summary"])
 for e in log['events']:print(e['n'],e['stage'],hex(e['value']),e['pending'],e['depth'])
