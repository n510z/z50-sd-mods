from pathlib import Path
import hashlib,json,sys,os,shutil,datetime,binascii
D=Path(__file__).resolve().parent
R=Path('E:/')
names=['MOD06.Z50','PLAYDBG.NKA','EG1630XL.BIN']
old='EG1630XH.BIN'
def digest(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def snapshot():
 return {f.name:digest(f) for f in R.iterdir() if f.is_file()}
def copy(a,b):
 with a.open('rb') as x,b.open('xb') as y:
  shutil.copyfileobj(x,y,1024*1024);y.flush();os.fsync(y.fileno())
 assert digest(a)==digest(b)
def run():
 assert __debug__ and shutil.disk_usage(R).total==32004636672 and shutil.disk_usage(R).free>100000000
 assert (R/'DCIM').is_dir() and (R/'NIKON').is_dir()
 rel=json.loads((D/'out/release.json').read_bytes())['files']
 last=json.loads((D.parent/'sd-menu-xh-r2/out/release.json').read_bytes())['files']
 before=snapshot()
 assert len(before)==49 and {k for k in before if k.upper().endswith('.BIN')}=={old}
 assert before[old]=='9a6511b5af8d5e24b83253a8cbca0112011c407119ccafae564e320390096a7b'
 assert all(before.get(k)==v for k,v in last.items())
 assert all(before.get(k)==v for k,v in rel.items() if k not in names)
 assert len(rel)==47 and all(digest(D/'out'/k)==rel[k] for k in names)
 assert rel[names[2]]=='18cdd15777b234658cb9f701f669fa769e6feebfe3b5a8e26af060cd3fb5b495'
 assert all(not (R/k).exists() for k in names[1:])
 print('Matched all XH files and reserved MOD06. New root count 50.')
 if sys.argv[1:]!=['--copy']:return
 folder=D/'report'/datetime.datetime.now().strftime('card-%Y%m%d-%H%M%S')
 folder.mkdir()
 print(folder,flush=True)
 def save(n,v):(folder/(n+'.json')).write_text(json.dumps(v,indent=2))
 save('before',before)
 for k in [old,names[0],'ZCLRA.CFG','ZCLRB.CFG']:
  if k in before:copy(R/k,folder/k)
 assert before==snapshot()
 # Stage all three files as new, flush and verify before replacing reserved entries.
 temps=[R/n for n in ('XLBOARD.TMP','XLPLAY.TMP','XLMENU.TMP')]
 assert not any(f.exists() for f in temps)
 for name,f in zip(reversed(names),temps):copy(D/'out'/name,f)
 assert digest(R/old)==digest(folder/old) and digest(R/names[0])==digest(folder/names[0])
 expected=dict(before)
 del expected[old];expected.update(rel)
 # Keep the first/only EG in the old directory slot.
 (R/old).rename(R/names[2])
 try:
  temps[0].replace(R/names[2])
  temps[1].rename(R/names[1])
  temps[2].replace(R/names[0])
  after=snapshot()
  assert after==expected and len(after)==50
  pos=list(after).index(names[2])+1
  assert pos<=50 and not binascii.crc_hqx((R/names[2]).read_bytes(),0)
 except Exception:
  if (R/names[2]).exists() and digest(R/names[2])==before[old] and not (R/old).exists():(R/names[2]).rename(R/old)
  print('Check card before ejecting. Backup:',folder)
  raise
 save('after',after)
 data=dict(release='XL',files=len(after),matched=len(rel),unchanged=sum(before.get(k)==v for k,v in after.items()),bin_index=pos,crc16=0,backup=old,updated={k:after[k] for k in names})
 save('verified',data);print(data)
if __name__=='__main__':run()
