"""Run only the compiled ARM SD menu parser in Unicorn. Never execute card apps."""
from pathlib import Path
from test_menu import Lab,CARD,sha,raw
import sys,json,re
def inspect(folder):
    files={}
    for path in folder.iterdir():
        name=path.name.upper()
        if not path.is_file() or not re.fullmatch(r'[A-Z0-9_]{1,8}\.(?:Z50|CFG|NKA|GDE|Z3D|NKC|NES)',name):continue
        key='A:\\'+name
        if key in files:raise ValueError('duplicate FAT name '+name)
        # The menu parser opens payload files only to check for their presence.
        with path.open('rb') as f:files[key]=f.read(1025) if path.suffix.upper() in ('.Z50','.CFG') else b'present'
    result={'eg':sha(raw)}
    for movie,mode in [(0,'photo'),(1,'movie')]:
        m=Lab()
        m.files.clear()
        m.files.update(files)
        m.movie=movie
        n=m.parse()
        if not 1<=n<=11:raise ValueError('parse returned '+str(n))
        def label(p):return bytes(m.u.mem_read(m.word(p),26)).split(b'\0')[0].decode('ascii')
        pages=[]
        for j in range(n):
            p=m.p+16+20*j
            start=m.word(p+4)
            pages.append(dict(slot=m.word(p+12),title=label(p),
                entries=[label(m.p+256+20*(start+k)) for k in range(m.word(p+8))]))
        result[mode]=pages
        invalid=m.word(m.p+256+128*20+10*1026+8)
        result[mode+'_invalid']=[f'MOD{i:02}.Z50' for i in range(1,11) if invalid&(1<<i)]
    return result
if __name__=='__main__':
    result=inspect(Path(sys.argv[1]) if sys.argv[1:] else CARD)
    print(json.dumps(result,indent=2))
    sys.exit(bool(result['photo_invalid'] or result['movie_invalid']))

