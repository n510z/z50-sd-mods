"""Build a new .NKA and its SD menu entry without touching the EG or the default card."""
import argparse
from pathlib import Path
import re
import sys

def app(src, entry, name, slot, title, scope, out):
    if not re.fullmatch('[A-Z0-9_]{1,8}',name) or not re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',entry):
        raise ValueError('invalid name or C symbol')
    if not 1<=slot<=10 or scope not in ('B','V','P') or not re.fullmatch('[ -~]{1,25}',title) or '|' in title:
        raise ValueError('invalid slot, scope or title')
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'emulator/tools'))
    import build_nka as gcc
    gcc.APPS['user']=([src.resolve(strict=True)],entry,name)
    data,info=gcc.build_app('user')
    out.mkdir(parents=True,exist_ok=True)
    binary=out/(name+'.NKA')
    manifest=out/f'MOD{slot:02d}.Z50'
    if manifest.exists() or binary.exists():raise FileExistsError('choose an unused output directory or slot')
    with binary.open('xb') as f:f.write(data)
    with manifest.open('xb') as f:
        f.write(f'Z50MOD 1|{scope}|{title}\napp|{name}.NKA|{title}\n'.encode('ascii'))
    return binary,manifest,info

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path)
    p.add_argument('entry')
    p.add_argument('name')
    p.add_argument('slot',type=int)
    p.add_argument('title')
    p.add_argument('--scope',choices=['V','B','P'],default='B')
    p.add_argument('--out',type=Path,default=Path('out/addon'))
    for item in app(**vars(p.parse_args())):print(item)

