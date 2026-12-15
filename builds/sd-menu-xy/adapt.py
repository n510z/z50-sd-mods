from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'sd-menu-xw/test_w.py').read_text()
s=s[:s.index('# 1. WI AFN')]+s[s.index('# 2. tkhd'):]
s=s.replace('EG1630XW','EG1630XY').replace('XW 2160','XY 2160').replace('tests.json','tags.json')
(D/'test_tags.py').write_text(s)
