import build as b
import tempfile,json,shutil
from pathlib import Path
eg=b.EG
card=b.CARD
with tempfile.TemporaryDirectory() as d:
    b.OUT=Path(d)
    b.CARD=b.OUT/'card'
    shutil.copytree(card,b.CARD)
    b.EG=b.OUT/eg.name
    import guides,looks
    guides.CARD=looks.CARD=b.CARD
    b.build()
    assert eg.read_bytes()==b.EG.read_bytes()
    info=json.loads(b.EG.with_suffix('.json').read_text())
    assert len(info['card'])==30
    assert all(b.sha((card/name).read_bytes())==h for name,h in info['card'].items())
    eg.with_suffix('.json').write_bytes(b.EG.with_suffix('.json').read_bytes())
    print('Identical EG and 30 SD assets',info['sha256'])
