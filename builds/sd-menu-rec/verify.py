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
from reference import sample,stream,pixels,reference
from build import LUT
from pack_cube import pack
import numpy as np
tests=read('cube-tests.json')
assert tests['passed'] and tests['groups']==7 and tests['sha256']==digest
live=read('live-tests.json')
assert live['sha256']==digest and live['passed'] and live['frames_changed'] and live['changed_by_scroll'] and live['off_cleared']
route=read('route.json')
assert route['sha256']==digest and route['targets']==['NKAAPP']+['Nikon']*8
dispatch=read('dispatch.json')
assert dispatch['sha256']==digest and dispatch['event']=='0x100002' and dispatch['passed']
assert dispatch['grid']['no_marker']=='stock-grid'
assert len(dispatch['grid'])==9 and dispatch['grid']['after_move_new']=='spawn'
assert dispatch['grid']['no_config']==dispatch['grid']['photo']=='stock-grid'
selector=read('qemu-live.json')
grid=read('qemu-grid.json')
for q in (selector,grid):
    assert q['sha256']==digest and q['passed'] and q['card']==meta['card'] and q['committed']=='ARCTIC'
    assert q['task']==[0,0,0]
assert grid['method']=='direct tile callback' and int(grid['callback'],16)==meta['symbols']['sd_tile_ok']
assert grid['frames']==selector['frames']
print('QEMU controlled display verified via selector dispatcher and direct grid callback')
for name in ('SUNSET','ARCTIC'):
    assert pack(LUT/(name+'.cube'))==(CARD/(name+'.Z3D')).read_bytes()
for section,n in [(read('recording.json')['images'][0],20),(read('encoder.json'),80)]:
    assert section['sha256']==digest and len(section['cases'])==n
    assert all(c['verdict']=='unknown_after_start_gate' and not c['movie_written'] for c in section['cases'])
extra = HERE/'report'/'custom-cross'
if (extra/'report.json').is_file():
    run = read('custom-cross/report.json')
    src = LUT/'CROSS.cube'
    before = (extra/'INPUT.R16').read_bytes()
    after = (extra/'RESULT.R16').read_bytes()
    assert run['sha256']==digest and sha(pack(src))==run['cube']
    assert sha(before)==run['input'] and sha(after)==run['output']
    assert run['load']==run['render']==0 and run['shape']==[4,90,160,3]
    assert abs(pixels(after).astype(int)-reference(src,pixels(before))).max()<=1
    print('CROSS user cube and 4 guest frames verified')
with ZipFile(EG.parent/'Z50-REC-card.zip','w',compression=ZIP_DEFLATED) as z:
    z.writestr('INPUT.R16',stream(sample()))
    for name in sorted(meta['card']):
        z.write(CARD/name,name)
with ZipFile(EG.parent/'Z50-REC-card.zip') as z:
    assert z.testzip() is None and len(z.namelist())==10 and z.read('INPUT.R16')==stream(sample())
    for name,hash_ in meta['card'].items():
        assert sha(z.read(name))==hash_
demo=EG.parent/'CROSS-demo.zip'
if demo.exists():
    with ZipFile(demo) as z:
        assert z.testzip() is None and len(z.namelist())==11
        assert z.read('USER0001.Z3D')==pack(LUT/'CROSS.cube')
        assert z.read('INPUT.R16')==stream(sample())
        for name in meta['card']:
            data=(CARD/name).read_bytes()
            if name=='Z50MENU.TXT':
                data=data.replace(b'cube|OFF|',b'cube|USER0001.Z3D|001 CROSS\ncube|OFF|')
            assert z.read(name)==data,name
        print('SD demo with CROSS verified')
print('ARM tests, 100 start checks and 10 card files verified',digest)
