"""Check XZ-card.zip against the pinned release. Python 3.10+, no SD or camera."""
import argparse, binascii, hashlib, json, zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
xz = here.parents[1] / 'builds/sd-menu-xz'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def require(condition, label):
    if not condition:
        raise SystemExit('FAIL ' + label)

def check(archive):
    image = 'EG1630XZ.BIN'
    expected = read(xz / 'kit.sha256.json')
    expected[image] = read(here / 'patches/chain.json')['builds']['XZ']['sha256']
    with zipfile.ZipFile(archive) as z:
        require(sorted(z.namelist()) == sorted([*expected, 'MODS/LOGS/']), 'unexpected or missing ZIP entries')
        data = {n: z.read(n) for n in expected}
        require(not z.testzip(), 'ZIP CRC')
    for name, blob in data.items():
        require(hashlib.sha256(blob).hexdigest() == expected[name], name)
        if name.endswith('.NKA'):
            require(blob[:4] == b'NKA1' and binascii.crc_hqx(blob[52:],0) == int.from_bytes(blob[34:36],'little'), name+' CRC')
        if name.endswith(('.Z3D','.D4P')):
            require(binascii.crc32(blob[:-4]) == int.from_bytes(blob[-4:],'little'), name+' CRC')
        if name.endswith('.D4P'):
            require(len(blob) == 816 and blob[4:8] == data[name[:-4]+'.Z3D'][-4:], name+' pair')
    require(binascii.crc_hqx(data[image],0) == 0, 'firmware CRC')
    modes, cubes, apps = [], [], []
    folders = {'cube':'LUTS', 'app':'APPS', 'guide':'GUIDES', 'rom':'NES'}
    for i in range(1,11):
        raw = data[f'MODS/MENU/MOD{i:02}.Z50']
        require(len(raw) <= 1024 and raw.startswith(b'Z50MOD 1|'), 'menu header')
        for line in raw.decode('ascii').splitlines()[1:]:
            op, arg, *_ = line.split('|')
            if op in folders and arg != 'OFF':
                require('MODS/'+folders[op]+'/'+arg in data, 'menu reference '+arg)
            if op == 'mode': modes.append(arg)
            if op == 'app': apps.append(arg)
            if op == 'cube': cubes.append(arg)
    require(modes == ['OG25','OG30'], 'recording modes')
    require(sorted(cubes) == ['OFF']+[f'ZC{i:02}.Z3D' for i in range(1,18)], 'looks')
    require({'CALPIC.NKA','CALVID.NKA','CALLUT.NKA'} <= set(apps), 'CAL menu')
    require(not any(n.endswith('.CFG') for n in data), 'user settings')
    for path, h in read(xz/'cal3/installed-picker.json')['files'].items():
        require(expected[path.replace(chr(92),'/')] == h, path)
    print('PASS', len(data), 'files, CRC and SHA-256, 10 menus, 2 modes, 17 looks + OFF, CAL apps')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path)
    check(parser.parse_args().archive)
