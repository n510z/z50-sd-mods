"""Verify all WY evidence and create repeatable card and upgrade archives."""
import zipfile
from build import *
if not __debug__ or EG==SOURCE:raise SystemExit('Use normal mode')
b=EG.read_bytes()
old=SOURCE.read_bytes()
meta=json.loads(EG.with_suffix('.json').read_bytes())
assert sha(old)==EXPECTED and sha(b)==meta['sha256']=='c8818b6ad1ad420c6424dd29e05810547063c6b3c96e2eeb9640d5b31283d6cf'
assert not binascii.crc_hqx(b,0) and len(b)==31451870
ref=bytearray(old[:-2])
for change in meta['edits']:
    i=int(change['address'],16)-BASE
    before,after=[bytes.fromhex(change[k]) for k in ('before','after')]
    assert len(before)==len(after) and ref[i:i+len(before)]==before
    ref[i:i+len(before)]=after
assert ref==b[:len(ref)] and len(ref)+BASE==int(meta['append_address'],16)
for f in ['wy-arm','real-tile-wy','qemu-saved','qemu-blank','qemu-photo','qemu-ir']:
    log=json.loads((HERE/'report'/(f+'.json')).read_bytes())
    assert log['sha256']==sha(b) and log.get('passed',log.get('menu_passed'))
    if f in ['qemu-saved','qemu-ir']:
        assert log['before_injection']['name']==('EMBER.Z3D' if f=='qemu-saved' else 'IRVIBES.Z3D')
        assert log['before_injection']['effect']==24 and len(log['frame'])==2
    if f=='qemu-blank':assert not log['before_injection']['effect'] and not log['root'] and not log['frame']
    if f=='qemu-photo':assert not log['frame'] and not log['initial']
assert 'OFF survives reboot' in json.loads((HERE/'report/wy-arm.json').read_bytes())['tests']
files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
assert len(files)==45
files[EG.name]=b
for name,data in files.items():
    p=Path(name)
    assert p.suffix!='.CFG' and len(p.stem)<=8 and len(p.suffix)<=4
    if p.suffix=='.Z3D':
        d=files[p.with_suffix('.D4P').name]
        assert d[:4]==b'D4P1' and len(d)==816 and d[4:8]==data[-4:]
        for f in [d,data]:assert binascii.crc32(f[:-4])==int.from_bytes(f[-4:],'little')
delta={n:v for n,v in files.items() if not (SOURCE.parent/n).exists() or (SOURCE.parent/n).read_bytes()!=v}
assert set(delta)=={'MOD01.Z50','OG30.LAB','IRVIBES.D4P',EG.name}
release=dict(camera_verified=False,firmware=sha(b),source=sha(old),files={k:sha(v) for k,v in files.items()},archives={})
for filename,items in [('WY-card.zip',files),('WX-to-WY.zip',delta)]:
    p=OUT/filename
    with zipfile.ZipFile(p,'w') as z:
        for n,data in sorted(items.items()):
            z.writestr(zipfile.ZipInfo(n,(2026,12,15,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==items
    release['archives'][filename]=dict(sha256=sha(p.read_bytes()),files=sorted(items))
    print(filename,p.stat().st_size,len(items),sha(p.read_bytes()))
(OUT/'release.json').write_text(json.dumps(release,indent=2))
