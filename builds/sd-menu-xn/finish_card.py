from card_xn import *
import binascii
from collections import Counter
q=ROOT/'report'/'card-20261216-104420'
old=q/'backup'/'EG1630XM.BIN'
src=ROOT/'out'/'EG1630XN.BIN'
dest=card/src.name
current=card/old.name
temporary=card/'EGXNNEW.TMP'
hold=card/'EGXMOLD.TMP'
def roots():
 return {f.name:sha(f) for f in card.iterdir() if f.is_file() and f.suffix.upper()!='.TMP'}
def stats():
 return {str(f.relative_to(card)):[f.stat().st_size,f.stat().st_mtime_ns] for f in (card/'DCIM').rglob('*') if f.is_file()}
def finish():
 verifycard()
 build=json.loads((ROOT/'report/build.json').read_text())
 expected=rel[src.name]
 check(sha(old)==prev and sha(src)==expected==build['sha256'],'backup or release mismatch')
 check(not binascii.crc_hqx(src.read_bytes(),0),'CRC')
 check(not dest.exists() and not hold.exists() and not temporary.exists(),'unexpected target exists')
 check(list(card.glob('EG1630*.BIN'))==[current],'unexpected firmware')
 before=json.loads((q/'root.json').read_text())
 check(roots()==before,'root files changed')
 original=json.loads((q/'dcim.json').read_text())
 check(stats()==original,'DCIM changed')
 check((q/'failures.json').is_file(),'batch still running')
 items=[]
 for path,size,name in scan(card):
  item=json.loads((q/(path.stem+'.json')).read_text())
  target=card/'Z50PLAY'/name
  check(item['checked'] and item['file']==name and item['verified_frames']==item['frames'] and item['all_idr'],'verification not complete')
  check(item['bytes']==target.stat().st_size and sha(target)==item['sha256'],'companion mismatch '+name)
  with target.open('rb') as f:a=f.read(1024)
  with path.open('rb') as f:b=f.read(1024)
  check(all(a[i:i+4]==b[i:i+4] for i in (4,28,44,52,56,232,236)),'header mismatch')
  items.append(item)
 check(len(items)==21 and {v['file'] for v in items}=={p.name for p in (card/'Z50PLAY').iterdir()},'companion list mismatch')
 print('verified companions',len(items),flush=True)
 carbon(src,temporary,expected)
 check(sha(current)==sha(old)==prev,'old firmware mismatch')
 current.rename(hold)
 try:
  temporary.rename(dest)
  with dest.open('r+b') as fp:os.fsync(fp.fileno())
  check(sha(dest)==expected and binascii.crc_hqx(dest.read_bytes(),0)==0,'bad readback')
 except Exception:
  if dest.exists():dest.rename(temporary)
  hold.rename(current)
  raise
 check(sha(hold)==sha(old)==prev,'unverified backup')
 hold.unlink()
 check(list(card.glob('EG1630*.BIN'))==[dest],'firmware list mismatch')
 after=roots()
 before.pop(current.name)
 check(after=={**before,src.name:expected} and stats()==original,'unexpected change')
 result=dict(verified=True,firmware=dest.name,sha256=expected,crc16=0,prior_copy=str(old),unchanged_other_root_files=len(before),unchanged_DCIM_size_and_mtime=len(original),copies=len(items),by_size=dict(Counter('x'.join(map(str,j['video'][-2:])) for j in items)),frames=sum(j['verified_frames'] for j in items),bytes=sum(j['bytes'] for j in items),free=shutil.disk_usage(card).free)
 (q/'verified.json').write_text(json.dumps(result,indent=2))
 (q/'all-copies.json').write_text(json.dumps(items,indent=2))
 print(result)
if __name__=='__main__':finish()
