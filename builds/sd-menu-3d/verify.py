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
iip=read('iip.json')
assert iip['cube']==meta['card']['SUNSET.Z3D']
for mode in ('stock','sunset'):
    assert iip[mode]['size']==[3840,2160] and iip[mode]['frames']==3
    assert sha((HERE/'report'/('iip-'+mode+'.h264')).read_bytes())==iip[mode]['sha256']
assert iip['mae_graded_to_target']<iip['mae_bypass_to_target']*.6
for fn,profile,output in [('qemu-3d.json','SUNSET','RESULT.R16'),('qemu-buttons.json','ARCTIC','ARCTIC.R16')]:
    src=LUT/(profile+'.cube')
    q=read(fn)
    data=(HERE/'report'/output).read_bytes()
    assert sha(data)==q['guest_rgb16'] and q['shape']==[8,90,160,3]
    assert q['sha256']==digest and q['card']==meta['card'] and q['rows']==21
    assert pack(src)==(CARD/(profile+'.Z3D')).read_bytes()
    assert abs(pixels(data).astype(int)-reference(src,sample())).max()==q['max_error']<=2
q=read('qemu-3d.json')
assert q['sha256']==digest and q['card']==meta['card']
assert q['nkc_match'] and q['rows']==21 and q['state'][1:]==[120<<16|100,5,1]
keys=read('qemu-buttons.json')
assert keys['sha256']==digest and keys['card']==meta['card']
assert keys['mode']==1 and keys['labels_ready'] and keys['nkc_match'] and keys['log12_match']
assert keys['state_after_keys'][1:]==[120<<16|100,6,1]
assert keys['screen']['sample']!=keys['down']['sample']
assert keys['menu']['task']==[0,0,0,0] and not any(bytes.fromhex(keys['menu']['alpha']+keys['menu']['sample']))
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
with ZipFile(EG.parent/'Z50-3DLUT-card.zip','w',compression=ZIP_DEFLATED) as z:
    z.writestr('INPUT.R16',stream(sample()))
    for name in sorted(meta['card']):
        z.write(CARD/name,name)
with ZipFile(EG.parent/'Z50-3DLUT-card.zip') as z:
    assert z.testzip() is None and len(z.namelist())==9 and z.read('INPUT.R16')==stream(sample())
    for name,hash_ in meta['card'].items():
        assert sha(z.read(name))==hash_
print('Build, 9 card files, 15 test groups, QEMU SD read/render, IIP+x264, 100 start checks and ZIP verified',digest)
