"""Offline Nikon Z50 C2.60 YA builder. Does not access any card or camera."""
import binascii
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
PKG = ROOT / 'Z_50_0260.bin'
IMAGE = 'EG1630YA.BIN'
EXPECTED = '9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139'

def require(ok, label):
    if not ok:
        raise SystemExit('FAIL: ' + str(label))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    require(sys.version_info[:2] >= (3, 10), 'Use Python 3.12')
    require(PKG.is_file(), 'Place the official Nikon Z_50_0260.bin next to build.py')
    require(sha(PKG.read_bytes()) == '69745c9e8f3156e936918e62a4a1fad18e7078e9ea3b95d8b8e08144b1542e49',
            'Incorrect Nikon Z 50 C2.60 package')
    dest = ROOT / 'out-YA'
    i = 1
    while dest.exists() or dest.is_symlink():
        i += 1
        dest = ROOT / f'out-YA-{i}'
    print('Inputs OK. Building XZ base and then YA...', flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT, prefix='.ya-build-') as folder:
        tree = ROOT
        out = Path(folder) / 'result'
        subprocess.run([sys.executable, '-I', '-S', '-B', '-X', 'utf8',
                        'experiments/ya-isp/build_ya.py', '--package', str(PKG), '-o', str(out)],
                       cwd=tree, check=True)
        expected = json.loads((tree/'builds/sd-menu-xz/kit.sha256.json').read_text(encoding='utf-8'))
        require(len(expected) == 98 and all(
            k.startswith('MODS/') and '..' not in k.split('/') and '\\' not in k and ':' not in k
            for k in expected), 'MODS manifest')
        expected[IMAGE] = EXPECTED
        card = out / 'SD-card'
        with zipfile.ZipFile(out/'YA-card.zip') as z:
            require(sorted(z.namelist()) == sorted([*expected, 'MODS/LOGS/']), 'card file list')
            require(z.testzip() is None, 'ZIP CRC')
            for name, digest in expected.items():
                require(sha(z.read(name)) == digest, name)
            require(binascii.crc_hqx(z.read(IMAGE), 0) == 0, 'firmware CRC16')
            require(z.read(IMAGE) == (out/IMAGE).read_bytes(), 'standalone BIN')
            z.extractall(card)
        for name, digest in expected.items():
            require(sha((card/name).read_bytes()) == digest, name)
        require((card/'MODS/LOGS').is_dir(), 'LOGS')
        (out/'SD-card-SHA256.txt').write_bytes(''.join(f'{expected[n]}  {n}\n' for n in sorted(expected)).encode('ascii'))
        out.rename(dest)
    print('PASS YA 99/99')
    print('SHA-256', EXPECTED, IMAGE)
    print('Folder:', dest/'SD-card')
    print('Archive:', dest/'YA-card.zip')

if __name__ == '__main__':
    main()
