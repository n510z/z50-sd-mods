from build_xa import *
import zipfile
fw=FW.read_bytes()
meta=json.loads(FW.with_suffix('.json').read_text())
assert meta['sha256']==sha(fw)=='ad0ffd74a615094bdbf535e1e6acc0f887ef9f33ecd8433c7cbaa1cf08703d4c'
assert binascii.crc_hqx(fw,0)==0
for case in ('arm','qemu-ir','qemu-blank','qemu-photo'):
    log=json.loads((HERE/'report'/f'{case}.json').read_text())
    assert log['sha256']==sha(fw) and log['passed']
wz=json.loads((WY/'out/release.json').read_text())
assert meta['wz_sha256']==wz['firmware']
kit={p.name:p.read_bytes() for p in (WY/'kit').iterdir() if p.is_file()}
assert len(kit)==45 and all(sha(data)==wz['files'][name] for name,data in kit.items())
kit[FW.name]=fw
assert not any(n.endswith('.CFG') for n in kit)
rel={'files':{k:sha(v) for k,v in kit.items()},'archives':{},'camera_verified':False}
for archive,files in [('WZ-to-XA.zip',[FW.name,'IRVIBES.Z3D','IRVIBES.D4P']),('XA-card.zip',sorted(kit))]:
    path=FW.parent/archive
    with zipfile.ZipFile(path,'w') as z:
        for n in files:z.writestr(zipfile.ZipInfo(n,(2026,12,15,0,0,0)),kit[n],compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.namelist()==files and all(z.read(n)==kit[n] for n in files)
    rel['archives'][archive]=dict(sha256=sha(path.read_bytes()),files=files)
    print(archive,len(files),path.stat().st_size)
(FW.parent/'release.json').write_text(json.dumps(rel,indent=2))
