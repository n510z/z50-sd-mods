"""Build a new virtual SD folder from the sample and any number of .cube files."""
import argparse
import re
from pathlib import Path
from zipfile import ZipFile
from pack_cube import pack
from check_card import check
from build import OUT, sha, EG
import json

def make(folder,profiles):
    meta=json.loads(EG.with_suffix('.json').read_text())
    with ZipFile(OUT/'Z50-3DLUT-card.zip') as z:
        files={name:z.read(name) for name in [*meta['card'],'INPUT.R16']}
    for k,digest in meta['card'].items():
        if sha(files[k])!=digest: raise ValueError('sample hash mismatch '+k)
    rows=[]
    for i,path in enumerate(profiles,1):
        if len(profiles)>107: raise ValueError('128 menu items maximum')
        title=re.sub('[^A-Z0-9 _-]','',path.stem.upper()).strip()[:20] or f'LUT {i}'
        name=f'USER{i:04d}.Z3D'
        files[name]=pack(path)
        rows.append(f'cube|{name}|{i:03d} {title}')
    menu=files['Z50MENU.TXT'].decode('ascii')
    files['Z50MENU.TXT']=menu.replace('cube|OFF|','\n'.join(rows)+'\ncube|OFF|').encode('ascii')
    folder.mkdir(parents=True,exist_ok=False)
    for name,data in files.items():
        with (folder/name).open('xb') as out:
            out.write(data)
    check(folder)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('profiles',type=Path,nargs='+')
    a=p.parse_args()
    make(a.out,a.profiles)
