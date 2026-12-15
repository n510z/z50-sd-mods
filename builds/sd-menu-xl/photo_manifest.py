from pathlib import Path
import json
p=Path('out/EG1630XL.json')
m=json.loads(p.read_text())
m.update(step='XL',source_path=str(Path('../sd-menu-xj/out/EG1630XJ.BIN').resolve()),source_sha256=m['source'],changed_offsets=[hex(int(e['site'],16)+j) for e in m['edits'] for j,(a,b) in enumerate(zip(bytes.fromhex(e['old']),bytes.fromhex(e['new']))) if a!=b])
p.write_text(json.dumps(m,indent=2))
