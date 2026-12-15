"""Check that recorded evidence and sample files belong to the same build."""
import binascii
import json
from pathlib import Path
from build import EG, CARD, HERE, sha
from zipfile import ZipFile, ZIP_DEFLATED

def read(name):
    return json.loads((HERE/'report'/name).read_text())

meta=json.loads(EG.with_suffix('.json').read_text())
data=EG.read_bytes()
digest=sha(data)
assert meta['sha256']==digest and not binascii.crc_hqx(data,0)
for name,hash_ in meta['card'].items():
    assert sha((CARD/name).read_bytes())==hash_
uni=read('unicorn.json')
assert uni['sha256']==digest and uni['passed'] and uni['tests']==8
q=read('qemu.json')
assert q['sha256']==digest and q['card']==meta['card']
assert q['nkc_match'] and q['rows']==16 and q['state'][1:]==[120<<16|100,5,1]
keys=read('qemu-keys.json')
assert keys['sha256']==digest and keys['card']==meta['card']
assert keys['mode']==1 and keys['labels_ready'] and keys['nkc_match'] and keys['log12_match']
assert keys['state_after_keys'][1:]==[120<<16|100,6,1]
assert keys['screen']['sample']!=keys['down']['sample']
assert keys['menu']['task']==[0,0,0,0] and not any(bytes.fromhex(keys['menu']['alpha']+keys['menu']['sample']))
for section,n in [(read('recording.json')['images'][0],20),(read('encoder.json'),80)]:
    assert section['sha256']==digest and len(section['cases'])==n
    assert all(c['verdict']=='unknown_after_start_gate' and not c['movie_written'] for c in section['cases'])
with ZipFile(EG.parent/'Z50-SDMENU-card.zip','w',compression=ZIP_DEFLATED) as z:
    for name in sorted(meta['card']):
        z.write(CARD/name,name)
with ZipFile(EG.parent/'Z50-SDMENU-card.zip') as z:
    assert z.testzip() is None and len(z.namelist())==6
    for name,hash_ in meta['card'].items():
        assert sha(z.read(name))==hash_
print('Build, 6 card files, 8 test groups, QEMU SD read, 100 start checks and ZIP verified',digest)
