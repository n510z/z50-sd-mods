from pathlib import Path
import binascii, json, zipfile, hashlib
D=Path(__file__).resolve().parent
out=D/'out'
def read(f):return json.loads(f.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
image=out/'EG1630XM.BIN'
fw=image.read_bytes()
assert __debug__ and sha(fw)==read(image.with_suffix('.json'))['sha256'] and binascii.crc_hqx(fw,0)==0
for f in ['qemu-saved','qemu-photo','rec','menu-play','switch','usb-handler','play-pixels','hooks','inputs','xm-screen','ptp-paths','replay-qemu-saved','ready-qemu-saved']:
 r=read(D/'report'/f'{f}.json')
 assert r['sha256']==sha(fw),f
 if f not in ('rec','ptp-paths'):assert r.get('menu_passed',r.get('passed')),f
assert len(read(D/'report/hooks.json')['cases'])==84
assert read(D/'report/xm-screen.json')['lcd']['all_bytes_equal']
assert read(D/'report/compare-og.json')['XM']['sha256']==sha(fw)
assert read(D/'report/qemu-saved.json')['bridge']['passed']
assert [r[1] for r in read(D/'report/replay-qemu-saved.json')['ram']]==[1,2,6,3]
assert [r[1] for r in read(D/'report/ready-qemu-saved.json')['ram']]==[1,2,6,4,3]
assert read(D/'report/photo-safety.json')['firmware_sha256']==sha(fw) and read(D/'report/photo-safety.json')['photo_safe']
assert sum(len(t['rows']) for t in read(D/'report/rec.json').values() if isinstance(t,dict))==39
core={f:(out/f).read_bytes() for f in [image.name,'MOD01.Z50','OG30.LAB','MOD06.Z50','PLAYDBG.NKA']}
full={p.name:p.read_bytes() for p in (D.parent/'sd-menu-wz/kit').iterdir() if p.is_file()}
full.update({p.name:p.read_bytes() for p in (D.parent/'sd-menu-xa/ir2').iterdir() if p.is_file()})
full.update(core)
rel=dict(revision="XM",camera_verified=False,crc16=0,files={k:sha(v) for k,v in full.items()},archives={})
for name,contents in [('XM-update.zip',core),('XM-card.zip',full)]:
 assert [k for k in contents if k.endswith('.BIN')]==[image.name]
 assert not any(k.endswith('.CFG') for k in contents)
 path=out/name
 with zipfile.ZipFile(path,'w') as z:
    for k,v in sorted(contents.items()):
        z.writestr(zipfile.ZipInfo(k,(2026,12,16,0,0,0)),v,compress_type=zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(path) as z:
    assert z.testzip() is None and set(z.namelist())==set(contents)
    assert all(z.read(k)==v for k,v in contents.items())
 rel['archives'][name]=dict(count=len(contents),sha256=sha(path.read_bytes()))
 print(name,rel['archives'][name])
(out/'release.json').write_text(json.dumps(rel,indent=2))
