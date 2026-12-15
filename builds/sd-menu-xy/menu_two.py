from pathlib import Path
import zipfile
D=Path(__file__).resolve().parent
rel=Path('MODS/MENU/MOD01.Z50')
old=(D.parent/'sd-menu-xx/kit'/rel).read_bytes()
assert old.splitlines()[-2:]==[b'mode|OG25:72/60|OG 4096x2304 TAG',b'mode|OG25:72/61|16x9 4096x2304 25p']
new=b''.join(old.splitlines(keepends=True)[:-2])
assert new.count(b'mode|')==2 and b'4096' not in new
rows=['OG 3840x2560 25p','OG 3216x2160 30p']
def prepare():
 path=D/'kit'/rel
 assert path.read_bytes() in [old,new]
 path.write_bytes(new)
 with zipfile.ZipFile(D/'out/OpenGate-2.zip','w',zipfile.ZIP_DEFLATED) as z:z.write(path,rel.as_posix())
if __name__=='__main__':prepare()
