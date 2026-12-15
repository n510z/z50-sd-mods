from pathlib import Path
import binascii, json, zipfile, hashlib
D=Path(__file__).resolve().parent
out=D/'out'
def read(f):return json.loads(f.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
image=out/'EG1630XJ.BIN'
fw=image.read_bytes()
assert __debug__ and sha(fw)==read(image.with_suffix('.json'))['sha256'] and binascii.crc_hqx(fw,0)==0
for f in ['qemu-saved','qemu-photo','rec','menu-play','switch','usb-handler','deferred','staggered','replay-xj']:
 d=read(D/'report'/f'{f}.json')
 assert d['sha256']==sha(fw)
 if f=='rec':
    assert sum(len(t['rows']) for t in d.values() if isinstance(t,dict))==39
 else:assert d.get('menu_passed',d.get('passed'))
r=read(D/'report/lab-xj.json')['images'][0]
assert r['sha256']==sha(fw) and len(r['cases'])==20 and all(v['verdict']=='unknown_after_start_gate' for v in r['cases'])
steps=read(D/'report/switch.json')['steps']
assert [s['slots'] for s in steps]==[60,60,40,60,36,60,40]
s=read(D/'report/photo-safety.json')
assert s['firmware_sha256']==sha(fw) and s['photo_safe'] and s['boot_checkpoint_reached'] and not s['static']['undeclared']
for f in ['MOD01.Z50','OG30.LAB']:
 assert (out/f).read_bytes()==(D.parent/'sd-menu-xg/out'/f).read_bytes()
a,b=[read(D/('report/video-map-'+ver+'.json'))['images'][0] for ver in ('xg','xj')]
assert b['sha256']==sha(fw) and all(a[k]==b[k] for k in ('mode_rows','limits','start_max_ms'))
assert len(read(D/'report/deferred.json')['cases'])==22
match=read(D/'report/replay-xj.json')
assert match['groups']==32 and match['orders']==len(match['cases'])==68 and len(match['negative'])==6
assert all(r['slots']==60 for r in match['cases'])
assert read(D/'report/staggered.json')['count']==342
assert sha(fw)=='baaeacafe75632b23305b83927194722316e9a09e7ac4702e38f27e47537447e'
core={f:(out/f).read_bytes() for f in [image.name,'MOD01.Z50','OG30.LAB']}
full={p.name:p.read_bytes() for p in (D.parent/'sd-menu-wz/kit').iterdir() if p.is_file()}
full.update({p.name:p.read_bytes() for p in (D.parent/'sd-menu-xa/ir2').iterdir() if p.is_file()})
full.update(core)
rel=dict(revision="XJ",camera_verified=False,crc16=0,files={k:sha(v) for k,v in full.items()},archives={})
for name,contents in [('XJ-update.zip',core),('XJ-card.zip',full)]:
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
