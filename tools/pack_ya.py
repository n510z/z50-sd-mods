"""Export a small standalone YA builder without bundling a firmware image."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = 'tools/z50fw/'
XZ = 'builds/sd-menu-xz/'


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8-sig'))


def inputs():
    paths = {n: n for n in (
        'LICENSE', '.gitignore', '.gitattributes', 'BUILD-YA.cmd', 'build.py',
        'experiments/ya-isp/build_ya.py', 'experiments/ya-isp/YA.json',
        TOOLS + 'check_xz.py', TOOLS + 'z50fw.py', TOOLS + 'patches/chain.json',
        XZ + 'kit.sha256.json', XZ + 'cal3/installed-picker.json')}
    paths.update({'README.md': 'YA.md', 'README.ru.md': 'YA.ru.md'})
    chain = read(TOOLS + 'patches/chain.json')['builds']
    name = 'XZ'
    seen = set()
    while name != 'stock':
        if name in seen:
            raise ValueError('Patch cycle at ' + name)
        seen.add(name)
        item = chain[name]
        path = TOOLS + 'patches/' + item['patch']
        paths[path] = path
        name = item['parent']
    for name, expected in read(XZ + 'kit.sha256.json').items():
        path = XZ + 'kit/' + name
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest() != expected:
            raise ValueError('Card file differs: ' + path)
        paths[path] = path
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new builder ZIP on the PC')
    args = parser.parse_args()
    paths = inputs()
    with zipfile.ZipFile(args.output, 'x') as z:
        for dst, src in sorted(paths.items()):
            path = (ROOT / src).resolve()
            if not path.is_relative_to(ROOT) or '..' in Path(dst).parts or Path(dst).anchor:
                raise ValueError(src)
            if path.suffix.lower() == '.bin' or dst.startswith('Z_50_'):
                raise ValueError('Unexpected firmware image: ' + src)
            data = path.read_bytes()
            if dst.endswith('.cmd'):
                data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            z.writestr(zipfile.ZipInfo('z50-sd-mods/' + dst, (2026, 12, 16, 0, 0, 0)),
                       data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(args.output) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP CRC error')
    print('YA standalone builder:', args.output, len(paths), 'files')


if __name__ == '__main__':
    main()
