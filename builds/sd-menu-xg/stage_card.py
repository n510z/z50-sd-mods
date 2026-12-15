"""Copy a verified XG update to the previously inventoried XF card. Never installs on camera."""
import datetime,json,os,hashlib,shutil,sys,binascii
from pathlib import Path
D=Path(__file__).resolve().parent
SHA='1b9661c3da31bd9631738b509590da6961ac92b9dd336811140062a598e4ab8e'
ORIG='67701819b90c6fecc7f05d5cdfc81242562ac050b05141d4b329e1d152d38cbd'
OLD='EG1630XF.BIN'
NEW='EG1630XG.BIN'
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def validate(ok,why):
 if not ok:raise ValueError(why)
def copynew(src,dst):
 with src.open('rb') as inp,dst.open('xb') as out:
  shutil.copyfileobj(inp,out,1024*1024)
  out.flush()
  os.fsync(out.fileno())
 validate(digest(src)==digest(dst),'readback '+str(dst))
def snapshot(root):
 files=[f for f in root.iterdir() if f.is_file()]
 validate(len(files)<=50,'root limit exceeded')
 return {f.name:digest(f) for f in files}
def main():
 root=Path('E:/')
 n=shutil.disk_usage(root)
 validate(31_000_000_000<n.total<33_000_000_000 and n.free>100_000_000,'Need the 32GB card with free space')
 validate((root/'DCIM').is_dir() and (root/'NIKON').is_dir(),'wrong card')
 rel=json.loads((D/'out/release.json').read_bytes())['files']
 validate(rel[NEW]==SHA and digest(D/'out'/NEW)==SHA and binascii.crc_hqx((D/'out'/NEW).read_bytes(),0)==0,'invalid XG')
 files=snapshot(root)
 validate({k for k in files if k.upper().startswith('EG') and k.upper().endswith('.BIN')}=={OLD} and files[OLD]==ORIG,'XF card required')
 validate(all(files.get(k)==v for k,v in rel.items() if k!=NEW),'other module changed since XF')
 print('Matched 32GB XF and all 45 companion files')
 if sys.argv[1:]!=['--copy']:return
 store=D/'report'/datetime.datetime.now().strftime('card-%Y%m%d-%H%M%S')
 store.mkdir()
 def save(k,d):(store/(k+'.json')).write_text(json.dumps(d,indent=2))
 save('before',files)
 for k in [OLD,'MOD01.Z50','OG30.LAB','ZCLRA.CFG','ZCLRB.CFG']:
  if k in files:copynew(root/k,store/k)
 tmp=root/'XGREADY.TMP'
 backup=root/'XFOLD.TMP'
 validate(not (backup.exists() or tmp.exists() or (root/NEW).exists()),'Unexpected staging file')
 copynew(D/'out'/NEW,tmp)
 validate(digest(root/OLD)==ORIG and digest(tmp)==SHA,'card changed')
 (root/OLD).rename(backup)
 try:
  tmp.rename(root/NEW)
  validate(digest(root/NEW)==SHA and digest(backup)==digest(store/OLD)==ORIG,'recheck')
 except Exception:
  backup.rename(root/OLD)
  raise
 backup.unlink()
 after=snapshot(root)
 save('after',after)
 expected=files.copy()
 del expected[OLD]
 expected[NEW]=SHA
 validate(expected==after and all(after[k]==v for k,v in rel.items()),'mismatch')
 save('verified',dict(bytes=(root/NEW).stat().st_size,sha256=after[NEW],root_files=len(after),bin_index=list(after).index(NEW)+1,package_matches=len(rel),backup=OLD))
 print(store,(store/'verified.json').read_text())
if __name__=='__main__':main()
