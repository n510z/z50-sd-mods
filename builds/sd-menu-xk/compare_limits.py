import sys,json
from pathlib import Path
sys.path.insert(0,'../../emulator/tools')
import export_video_map as vm

def export(code):
 m=vm.export([vm.b.ROOT/'../open+lut'/('sd-menu-xg' if code=='XG' else Path(__file__).resolve().parent.name)/'out'/('EG1630'+code+'.BIN')])
 Path('report/video-map-'+code.lower()+'.json').write_text(json.dumps(m,indent=2))
 r=m['images'][0]
 print(code,r.keys(),r['start_max_ms'],sum(x['table_above_start_bound'] for x in r['limits']))
 return r
old=export('XG')
if Path('out/EG1630XK.BIN').exists():
 new=export('XK')
 assert old['limits']==new['limits'] and old['start_max_ms']==new['start_max_ms']
