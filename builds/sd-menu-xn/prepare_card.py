"""Batch prepare just the missing XN companions. Default is list-only."""
from prepare import *
def scan(root):
 dcim=root/'DCIM'
 check(dcim.is_dir(),'Expected a card or an archive containing DCIM')
 for path in sorted(dcim.glob('*/*')):
  if not path.is_file() or path.suffix.upper()!='.MOV':continue
  with path.open('rb') as f:b=f.read(1024)
  if len(b)!=1024 or b[4:8]!=b'ftyp' or b[28:32]!=b'moov' or b[152:156]!=b'tkhd':continue
  size=(u(b,232)>>16,u(b,236)>>16)
  if size not in ((3840,2560),(4096,2304)):continue
  yield path,size,fnv(b)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('card',type=Path)
 ap.add_argument('--write',action='store_true',help='create missing files in Z50PLAY only')
 args=ap.parse_args()
 results=[];failed=False
 for path,size,name in scan(args.card):
  target=args.card/'Z50PLAY'/name
  print(path,size,name,flush=True)
  try:
   if target.exists():
    check(not target.is_symlink() and target.is_file(),'not a regular companion file')
    info=verify(path,target)
    info['status']='present'
   elif args.write:
    folder=target.parent
    check(not folder.is_symlink() and not folder.is_junction(),'unexpected redirected folder')
    info=prepare(path,args.card)
    info['status']='created'
   else:info={'status':'missing'}
  except Exception as ex:
   failed=True;info={'status':'error','error':str(ex)}
  info.update(source=str(path),file=name)
  results.append(info);print(info,flush=True)
 if args.write:
  import datetime
  log=ROOT/'report'
  log.mkdir(exist_ok=True)
  (log/datetime.datetime.now().strftime('card-%Y%m%d-%H%M%S-%f.json')).write_text(json.dumps(results,indent=2))
 if failed:raise SystemExit(1)
if __name__=='__main__':main()
