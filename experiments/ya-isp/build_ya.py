"""Create a separate YA candidate from C2.60 and the pinned XZ kit. PC only."""
from pathlib import Path
import argparse
import json
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / 'tools/z50fw'))
import z50fw
import check_xz


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('-o', '--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Choose a new output directory')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        z50fw.cmd_latest(argparse.Namespace(package=args.package, stock=None, out=root))
        check_xz.check(root/'XZ-card.zip')
        patch = json.loads((here/'YA.json').read_text(encoding='utf-8'))
        raw = z50fw.apply_patch((root/'EG1630XZ.BIN').read_bytes(), patch)
        if not z50fw.crc_ok(raw) or b'LOADING ISP' not in raw or b'ISP READY' not in raw:
            raise ValueError('Invalid YA candidate')
        args.out.mkdir(parents=True, exist_ok=False)
        fw = args.out / 'EG1630YA.BIN'
        archive = args.out / 'YA-card.zip'
        fw.write_bytes(raw)
        z50fw.cmd_card(argparse.Namespace(firmware=fw, addons=[root/'XZ-card.zip'],
                                         file=[], keep_cfg=False, out=archive))
        with zipfile.ZipFile(root/'XZ-card.zip') as old, zipfile.ZipFile(archive) as new:
            expected = set(old.namelist()) - {'EG1630XZ.BIN'}
            if sorted(new.namelist()) != sorted(expected | {fw.name}) or new.read(fw.name) != raw:
                raise ValueError('Unexpected card files')
            for name in expected:
                if old.read(name) != new.read(name):
                    raise ValueError('Changed add-on ' + name)
        print('PASS YA candidate', z50fw.sha(raw), archive)


if __name__ == '__main__':
    main()
