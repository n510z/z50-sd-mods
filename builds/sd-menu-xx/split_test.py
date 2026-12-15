from pathlib import Path
p=Path('test_lut.py')
s=p.read_text()
s=s.replace('m,mount=make(1,config=False)','''from test_wz import launch
from test_live import LCD,Y,UV
'''+s[s.index("def select_mode("):s.index("movie=int(")]+'m,mount=make(1,config=False)')
a=s.index('from test_wz import launch',s.index('def pick('))
s=s[:a]+s[s.index('movie=int(',a):]
p.write_text('from xx_lab import *\n'+s[s.index('# The base harness'):])
Path('xx_lab.py').write_text(s[:s.index('# The base harness')])
