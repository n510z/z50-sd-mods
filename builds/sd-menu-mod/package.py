"""Release the reproducible lab image and a clean set of SD files, excluding user state."""
from build import HERE, CARD, EG, OUT, sha
from reference import stream, sample
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import binascii,json,re

def package():
    info=json.loads(EG.with_suffix('.json').read_text())
    image=EG.read_bytes()
    assert sha(image)==info['sha256'] and not binascii.crc_hqx(image,0)
    files={}
    for name,digest in info['card'].items():
        if not re.fullmatch(r'MOD(0[1-79])\.Z50|(DENDY|LEVEL)\.NKA|SCROLL\.NES|(SUNSET|ARCTIC|IRVIBES|NORDIC|EMBER|SILVER)\.Z3D|(CINE|WARM|LOG10|LOG12)\.NKC|(GOLD|FRAME|THIRDS|SPIRAL(?:X|Y|XY)?|TRIANGLE|DIAG)\.GDE',name):
            continue
        blob=(CARD/name).read_bytes()
        assert sha(blob)==digest,name
        files[name]=blob
    files['INPUT.R16']=stream(sample())
    assert len(files)==31
    for name in ['native-unit','modules','cube-tests','live-tests','assist','tabs','looks','looks/tests']:
        test=json.loads((HERE/'report'/(name+'.json')).read_text())
        assert test['sha256']==info['sha256'] and test.get('passed',test.get('toggles')),name
    path=OUT/'Z50-MOD-card.zip'
    with ZipFile(path,'w') as z:
        for k,v in sorted(files.items()):
            z.writestr(ZipInfo(k),v,compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        assert z.testzip() is None and all(z.read(k)==v for k,v in files.items())
    out=dict(eg_sha256=info['sha256'],camera_verified=False,crc_residue=0,
             archive_sha256=sha(path.read_bytes()),files={k:sha(v) for k,v in files.items()})
    (OUT/'release.json').write_text(json.dumps(out,indent=2))
    print(out['eg_sha256'],len(files),out['archive_sha256'])
if __name__=='__main__':package()

