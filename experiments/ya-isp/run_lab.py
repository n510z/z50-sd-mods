"""Build a copy in a freshly prepared z50fw workspace and run the YA tests."""
import argparse
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument('workspace', type=Path)
args = parser.parse_args()
src = Path(__file__).resolve().parent
ws = args.workspace.resolve()
xz = ws / 'open+lut/sd-menu-xz'
lab = xz.with_name('ya-isp-test')
if lab.exists():
    parser.error('Use a workspace without an existing ya-isp-test directory')
if not (xz/'out/EG1630XZ.BIN').is_file() or not (xz/'kit/MODS').is_dir():
    parser.error('Prepare the XZ workspace and images with z50fw verify --ws first')
shutil.copytree(xz, lab, ignore=shutil.ignore_patterns('out', 'report', '__pycache__'))
for d in ['out', 'report']:
    (lab/d).mkdir()
for name in ('build_xz.py', 'xx_lab.py', 'xz.c', 'test_early.py', 'test_early_rgb.py',
             'test_early_cancel.py', 'test_early_ab.py'):
    shutil.copyfile(src/name, lab/name)


def run(*names):
    subprocess.run([sys.executable, '-B', *names], cwd=lab, check=True,
                   env=dict(os.environ, Z50_WORKSPACE=str(ws), PYTHONUTF8='1'))


run('build_xz.py')
# Keep the original internal filename in this isolated copy for XZ harness compatibility.
sha = hashlib.sha256((lab/'out/EG1630XZ.BIN').read_bytes()).hexdigest()
if sha != '9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139':
    raise SystemExit('Unexpected YA image ' + sha)
for mode in (['--photo'], []):
    run('test_early_ab.py', '--xz', *mode)
    for name in ('test_early_ab.py', 'test_early.py', 'test_early_rgb.py', 'test_early_cancel.py'):
        run(name, *mode)
print('PASS YA early ISP, 10 runs', sha)
