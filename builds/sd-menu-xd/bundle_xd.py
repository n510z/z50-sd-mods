from build_xd import *
import zipfile,capstone
src=SOURCE.read_bytes()
fw=FW.read_bytes()
meta=json.loads(FW.with_suffix('.json').read_text())
assert sha(fw)==meta['sha256'] and binascii.crc_hqx(fw,0)==0 and sha(src)==XB
assert len(fw)==meta['length'] and len(fw)<0x1e00000
base=bytearray(fw[:len(src)-2])
cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
cs.skipdata=True
for e in meta['edits']:
    site=int(e['site'],16)
    off=site-BASE
    size=len(e['old'])//2
    assert fw[off:off+size].hex()==e['new']
    base[off:off+size]=bytes.fromhex(e['old'])
    for pc,n,m,o in cs.disasm_lite(src[off-1024:off+size+1024],site-1024):
        if (m.startswith('b') or m in ('cbz','cbnz')) and '#0x' in o:
            if site<=pc<site+size:continue  # internal branch replaced along with its target
            dest=o.split('#0x')[-1]
            if all(ch in '0123456789abcdef' for ch in dest):
                assert not site<int(dest,16)<site+size, (e,hex(pc),m,o)
assert base==src[:-2]
for name in ('sampling','play','rec','lut','qemu-saved','qemu-photo','qemu-blank'):
    r=json.loads((HERE/'report'/f'{name}.json').read_text())
    assert r['sha256']==sha(fw) and r.get('passed',r.get('menu_passed'))
kit={p.name:p.read_bytes() for p in (HERE.parent/'sd-menu-wz/kit').iterdir() if p.is_file()}
kit.update({p.name:p.read_bytes() for p in (HERE.parent/'sd-menu-xa/ir2').iterdir()})
sums=json.loads((HERE.parent/'sd-menu-xa/report/ir-backup-20261215-212807/readback.json').read_text())
assert len(kit)==45 and all(sha(data)==sums[n] for n,data in kit.items())
kit[FW.name]=fw
assert not any(n.endswith('.CFG') for n in kit)
rel={'files':{n:sha(data) for n,data in kit.items()},'archives':{},'camera_verified':False}
for name,names in [('XB-to-XD.zip',[FW.name]),('XD-card-IR2.zip',sorted(kit))]:
    path=FW.parent/name
    with zipfile.ZipFile(path,'w') as z:
        for n in names:z.writestr(zipfile.ZipInfo(n,(2026,12,15,0,0,0)),kit[n],compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.namelist()==names and all(z.read(n)==kit[n] for n in names)
    rel['archives'][name]=dict(sha256=sha(path.read_bytes()),files=names)
    print(name,len(names),path.stat().st_size)
(FW.parent/'release.json').write_text(json.dumps(rel,indent=2))

