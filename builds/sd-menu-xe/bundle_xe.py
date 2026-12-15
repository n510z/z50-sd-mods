# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import json,hashlib,zipfile,binascii
HERE=Path(__file__).resolve().parent
FW=HERE/'out/EG1630XE.BIN'
def sha(b):return hashlib.sha256(b).hexdigest()
fw=FW.read_bytes()
meta=json.loads(FW.with_suffix('.json').read_text())
assert sha(fw)==meta['sha256'] and binascii.crc_hqx(fw,0)==0
for name in ('xe','qemu-saved','qemu-photo'):
    r=json.loads((HERE/'report'/f'{name}.json').read_text())
    assert r['sha256']==sha(fw) and r.get('passed',r.get('menu_passed')),name
rel={'EG1630XE.BIN':meta['sha256'],'xd_sha256':meta['xd_sha256'],'archives':{},'camera_verified':False}
path=FW.parent/'XD-to-XE.zip'
with zipfile.ZipFile(path,'w') as z:
    z.writestr(zipfile.ZipInfo(FW.name,(2026,12,15,0,0,0)),fw,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None and z.read(FW.name)==fw
rel['archives'][path.name]=sha(path.read_bytes())
(FW.parent/'release.json').write_text(json.dumps(rel,indent=2))
print(json.dumps(rel,indent=1))
