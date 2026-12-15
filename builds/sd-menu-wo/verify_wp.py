"""Validate the WO-to-WP delta and saved tests before placing a candidate on removable media."""
from pathlib import Path
import json, hashlib, binascii, struct, zipfile
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
HERE=Path(__file__).resolve().parent
WO=HERE.parents[1]/'mv10/apps/out/usbw/EG1630WO.BIN'
WP=HERE/'out/EG1630WP.BIN'
old='39cbfe04bd0a0e62532451f4b7f46474e18b74784a306b267575ce4f44d511ac'
new='c3c1d812002f393b64ae4bb330c3fdeb4ef589f03d55d7a5dc9afe9826ffbb2d'
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads((HERE/p).read_text(encoding='utf8'))
def verify(package=True):
    if not __debug__:raise RuntimeError('Use normal Python with assertions enabled')
    original=WO.read_bytes()
    raw=WP.read_bytes()
    data=read('out/EG1630WP.json')
    assert old==digest(original)==data['source_sha256'] and new==digest(raw)==data['sha256']
    assert not any(binascii.crc_hqx(v,0) for v in (raw,original))
    base=0x10020000
    start=int(data['append_address'],16)
    assert start==base+len(original)-2 and not data['exclusive_sites']
    s=bytearray(original[:-2])
    for e in data['edits']:
        pos=int(e['address'],16)-base
        a,b=bytes.fromhex(e['before']),bytes.fromhex(e['after'])
        assert s[pos:pos+len(a)]==a and len(a)==len(b)
        s[pos:pos+len(a)]=b
    assert s==raw[:len(s)]
    for h in read(WO.with_suffix('.json'))['hooks'].values():
        p=int(h['entry'],16)-base
        assert raw[p:p+h['window']]==original[p:p+h['window']]
    assert raw[0x11e18318-base:start-base]==original[0x11e18318-base:start-base]
    thumb=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
    pc=0x11e179c8
    branch=next(thumb.disasm(raw[pc-base:pc-base+4],pc))
    assert branch.mnemonic=='bl' and int(branch.op_str.lstrip('#'),16)==(data['symbols']['sd_menu']&~1)
    for symbol,ptr in data['symbols'].items():
        assert ptr&1 and start<=ptr<base+len(raw)-2,symbol
    boot=read('report/wp-boot.json')
    assert boot['firmware_sha256']==new and boot['boot_checkpoint_reached'] and boot['photo_safe']
    assert not boot['static']['undeclared'] and not boot['static']['photo_columns_touched']
    assert not boot['guest_faults']['exceptions'] and not data['camera_verified']
    images=read('report/recording.json')['images']
    assert [x['name'] for x in images]==['EG1630WP','EG1630WO']
    assert images[0]['cases']==images[1]['cases'] and len(images[0]['cases'])==20
    assert all(x['verdict']=='unknown_after_start_gate' and not x['movie_written'] for x in images[0]['cases'])
    tested=[]
    for name in ['native-photo','native-movie','native-unit','modules','tabs','live-tests','assist']+(['cube-tests','looks','looks/tests'] if package else []):
        m=read('report/'+name+'.json')
        assert m['sha256']==new and m.get('passed',m.get('toggles')),name
        tested.append(name)
    print('WO and WP verified. All 18 S156 hook windows unchanged. Boot and 20 initial recorder states checked.')
    if not package:return
    r=read('out/release.json')
    z=HERE/'out/WP-card.zip'
    assert r['eg_sha256']==new and r['archive_sha256']==digest(z.read_bytes())
    with zipfile.ZipFile(z) as f:
        assert len(f.namelist())==31 and sorted(f.namelist())==sorted(r['files'])
        for k,h in r['files'].items():
            assert k==Path(k).name and digest(f.read(k))==h
            if k!='INPUT.R16':assert digest((HERE/'card'/k).read_bytes())==h==data['card'][k]
    out=dict(sha256=new,source=old,archive_sha256=r['archive_sha256'],reports=tested,entries=31,
             unchanged_s156_windows=18,boot_checkpoint=True,unknown_after_start_gate=20,
             physical_camera_tested=False,full_3d_lut_in_encoder=False)
    (HERE/'report/check-wp.json').write_text(json.dumps(out,indent=2))
    print('Package verified.',r['archive_sha256'])
if __name__=='__main__':verify()

