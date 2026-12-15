"""Create a local WW card kit from verified WP files and tested extensions. No hardware access."""
from pathlib import Path
import hashlib,json,zipfile,binascii
HERE=Path(__file__).resolve().parent
OUT=HERE/'out'
WP=HERE.parent/'sd-menu-wo/out'
def sha(b):return hashlib.sha256(b).hexdigest()
def bundle():
    base=json.loads((WP/'release.json').read_bytes())
    meta=json.loads((OUT/'EG1630WW.json').read_bytes())
    eg=(OUT/'EG1630WW.BIN').read_bytes()
    assert sha(eg)==meta['sha256']=='cff102e6b607ea5cd91c72b01c0b6c9a5c0230f113c7b9871e6f73772009f154'
    assert not binascii.crc_hqx(eg,0) and not meta['exclusive_sites']
    for n in ['direct-arm','direct-cost','native-movie','native-photo','native-unit','startup-ww','real-tile-ww','cold-entry-ww','tabs','tab-keys','direct-arm','hue-arm','combined','live-tests','library-test']:
        report=json.loads((HERE/'report'/(n+'.json')).read_bytes())
        assert report['sha256']==meta['sha256'] and report['passed'],n
    assert sha((WP/'WP-card.zip').read_bytes())==base['archive_sha256']
    with zipfile.ZipFile(WP/'WP-card.zip') as z:
        files={name:z.read(name) for name in base['files']}
    for name,digest in base['files'].items():
        assert sha(files[name])==digest
        if name in ('MOD03.Z50','MOD04.Z50'):
            data=(HERE/'card'/name).read_bytes()
            assert data==files[name].replace(b'\n',b'\nbind|SETUP|PAGE\n',1)
            files[name]=data
        if name!='INPUT.R16':assert meta['card'][name]==sha(files[name])
    assert len(files)==31
    for name,digest in report['files'].items():
        assert name not in files
        files[name]=(OUT/'library'/name).read_bytes()
        assert sha(files[name])==digest
    assert len(files)==36
    assert b'MONITOR.ON' not in eg and meta['checked_arm_and_thumb_bytes']>12000
    from pack_hue import pack
    for cube in sorted([*list((HERE/'card').glob('*.Z3D')),HERE/'out/library/LUT01.Z3D']):
        name=cube.stem+'.H32'
        files[name]=(OUT/'hue'/name).read_bytes()
        assert files[name]==pack(cube) and files[cube.name]==cube.read_bytes()
    assert len(files)==43
    arm=json.loads((HERE/'report/direct-arm.json').read_bytes())['d4p']
    model=json.loads((HERE/'report/direct-fit.json').read_bytes())['profiles']
    assert len(model)==len(arm)==7
    for name,digest in arm.items():
        cube=Path(name).stem+'.Z3D'
        data=(OUT/'direct'/name).read_bytes()
        assert sha(data)==digest==model[cube]['sha256']
        assert len(data)==816 and data[:4]==b'D4P1' and data[4:8]==files[cube][-4:]
        assert binascii.crc32(data[:-4])==int.from_bytes(data[-4:],'little')
        files[name]=data
    files['DIRECT4.ON']=b'WW'
    files['HUE32.ON']=b'WS ISP'
    files['WW-TEST-RU.txt']=(HERE/'WW-TEST-RU.txt').read_bytes()
    files['EG1630WW.BIN']=eg
    path=OUT/'WW-card.zip'
    with zipfile.ZipFile(path,'w') as z:
        for name,data in sorted(files.items()):
            assert Path(name).name==name and name not in ('.','..')
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        assert not z.testzip() and all(z.read(k)==v for k,v in files.items())
    result=dict(sha256=meta['sha256'],camera_verified=False,archive_sha256=sha(path.read_bytes()),
                files={k:sha(v) for k,v in files.items()})
    (OUT/'release.json').write_text(json.dumps(result,indent=2))
    print('Verified',path,len(files),result['archive_sha256'])
if __name__=='__main__':bundle()
