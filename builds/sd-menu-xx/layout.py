from pathlib import Path
import json,hashlib,shutil,binascii
D=Path(__file__).resolve().parent
sd=Path('E:/')
dirs={'.Z50':'MENU','.D4P':'LUTS','.Z3D':'LUTS','.NKC':'LUTS','.GDE':'GUIDES','.CFG':'CONFIG','.LAB':'CONFIG','.ON':'CONFIG','.NKA':'APPS','.NES':'NES','.HTM':'TOOLS'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
kit=D/'kit'
firmware=D/'out/EG1630XX.BIN'
app=D/'out/DENDY.NKA'
src=D/'original'
build=json.loads((D/'report/build.json').read_text())
def prepare():
 assert __debug__ and sha(sd/'EG1630XW.BIN')==build['parent']
 assert not (sd/'MODS').exists()
 for folder in set(dirs.values())|{'LOGS'}:(kit/'MODS'/folder).mkdir(parents=True,exist_ok=True)
 log={}
 for f in sd.iterdir():
  if not f.is_file() or f.suffix not in dirs and f.name!='EG1630XW.BIN':continue
  b=src/f.name
  if not b.exists():shutil.copyfile(f,b)
  assert sha(b)==sha(f)
  if f.suffix=='.BIN':continue
  dst=kit/'MODS'/dirs[f.suffix]/f.name
  shutil.copyfile(app if f.name=='DENDY.NKA' else b,dst)
  log[f.name]=dict(old=sha(f),new=sha(dst),dest=dst.relative_to(kit).as_posix())
 assert len(log)==61 and sha(firmware)==build['sha'] and sha(app)==build['dendy']
 (D/'report/layout.json').write_text(json.dumps(log,indent=1))
 print(len(log),{p.name:len(list(p.iterdir())) for p in (kit/'MODS').iterdir()})
if __name__=='__main__':prepare()
