from pathlib import Path
import sys,json,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import build_nka as gcc
xm=D.parent/'sd-menu-xm/out'
def sha(b):return hashlib.sha256(b).hexdigest()
fw=sha((xm/'EG1630XM.BIN').read_bytes())
assert fw=='9da748669619739b16141a605440eafe347a97f2c7fe10807ffc58f145cb6373'
gcc.APPS['play4']=([D/'module.c'],'debug_main','PLAYDBG')
data,info=gcc.build_app('play4')
info.update(target=fw,nka=sha(data),old=sha((xm/'PLAYDBG.NKA').read_bytes()),length=len(data))
(D/'out/PLAYDBG.NKA').write_bytes(data)
(D/'report/build.json').write_text(json.dumps(info,indent=2))
print(info)
