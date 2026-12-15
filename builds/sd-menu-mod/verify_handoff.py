"""Read-only consistency check for the 2026-12-15 SD MOD 1.2 handoff. Python 3."""
from pathlib import Path
import binascii
import hashlib
import json
import zipfile

HERE = Path(__file__).resolve().parent
EG = 'dedcd892655e18783bef27857ca6c46e13f5735b913794867a3d0c5ad1dd56c0'
SD = '13c1a4ab46de3b1f38cf6eec83fb210a2cd7cc19c3ec7674a35de1b41022858f'
EMU = 'e35dc3a7007066452bebcc9fc01f4f4ab12f0d1e980dcfbca1b5edd7b0d57efd'

def read(name):
    return json.loads((HERE / name).read_text(encoding='utf-8-sig'))

def check(ok, what):
    if not ok:
        raise ValueError('Different or missing evidence: '+str(what))

def verify():
    checked = {}
    def digest(name):
        key = Path(name).as_posix()
        if key not in checked:
            checked[key] = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        return checked[key]
    release = read('out/release.json')
    info = read('out/Z50-MOD.json')
    check(info['sha256']==release['eg_sha256']==EG==digest('out/Z50-MOD.eg'),'EG')
    check(not release['camera_verified'] and not info['camera_verified'],'scope')
    check(not binascii.crc_hqx((HERE/'out/Z50-MOD.eg').read_bytes(),0),'EG CRC')
    check(release['archive_sha256']==SD==digest('out/Z50-MOD-card.zip'),'SD')
    with zipfile.ZipFile(HERE/'out/Z50-MOD-card.zip') as z:
        check(len(z.namelist())==31 and sorted(z.namelist())==sorted(release['files']),'card list')
        for name,expected in release['files'].items():
            check(hashlib.sha256(z.read(name)).hexdigest()==expected,name)
    exe = 'qemu-z50-rec-lcd.exe'
    check(digest('out/monitor/'+exe)==read('out/monitor/lcd-build.json')[exe]==EMU,exe)
    results = {}
    for key in ('modules','native-unit','cube-tests','live-tests','assist','looks','looks/tests','tabs',
                'keys-log12','post-record','card-index','develop','LOG10/movie'):
        path = 'report/'+key+'.json'
        data = read(path)
        check(data.get('sha256',data.get('eg'))==EG,key)
        if key=='modules':
            check(all(data[f] for f in ('toggles','reload','rate_and_mode','invalid_skipped')),key)
        elif key=='card-index':
            check(not data['movie_invalid'] and not data['photo_invalid'],key)
        elif key=='develop':
            for p in data['profiles']:
                check(digest('out/'+p['name'])==p['sha256'],p['name'])
        elif key=='LOG10/movie':
            check(data['emulator']==EMU and data['frames']==data['encoder_calls']==60,key)
            check(data['movie']==digest('report/LOG10/LOG10.mov')==digest('report/LOG10/capture/fat-001.mov'),key)
            check(data['playback']==digest('report/LOG10/LOG10-view.mov'),key)
            check(data['input_sha256']==digest('report/LOG10/capture/first.nv12'),key)
            check(data['display']['returned_to_live'] and data['method']['assist'],key)
        else:
            check(data['passed'],key)
        results[key]=digest(path)
    print('SD MOD 1.2 | EG CRC OK | 31 ZIP entries | LCD QEMU |',len(results),'matching reports')
    print('LOG10 MOV, playback, NV12 and both inverse LUTs match saved hashes.')
    print('Checks saved artifacts only. No emulator run or hardware test.')
    return checked

if __name__=='__main__':
    verify()

