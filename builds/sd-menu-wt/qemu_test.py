"""Boot the actual EG. Inject calls on CPU 02, never replace the kernel or file services."""
import json
import struct
import sys
import tempfile
from pathlib import Path
import shutil
from build import EG, ROOT, CARD, HERE, sha
sys.path.insert(0,str(ROOT/'emulator/emulator'))
import create_sd, fat_list
from reference import sample, stream, pixels, reference, encode
from build import LUT
import numpy as np
import z50_input
import record_probe as rp
from session_z50 import Session


def fat(path,files=None):
    # Avoid materialising gigabytes of unused virtual FAT32 on Windows.
    import sys
    if sys.platform=='win32':
        import ctypes,msvcrt
        from ctypes import wintypes as w
        import types
        class Sparse(type(path)):
            def open(self,mode):
                f=super().open(mode)
                ctl=ctypes.windll.kernel32.DeviceIoControl
                done=w.DWORD()
                if not ctl(w.HANDLE(msvcrt.get_osfhandle(f.fileno())),0x900c4,None,0,None,0,ctypes.byref(done),None):
                    f.close()
                    raise ctypes.WinError()
                def grow(size):
                    # CRT _chsize_s may explicitly write the entire zero gap.
                    f.seek(size-1)
                    f.write(bytes(1))
                    f.seek(0)
                    return size
                f.truncate=grow
                return f
        f=create_sd.create
        create=types.FunctionType(f.__code__,dict(f.__globals__,Path=Sparse),f.__name__,f.__defaults__)
    else: create=create_sd.create
    info=create(path,4096,cluster_kib=32)
    fat1=(create_sd.START+create_sd.RESERVED)*512
    size=info['fat_sectors']*512
    root=fat1+size*2
    if files is None:
        files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
        files['INPUT.R16']=stream(sample())
    with path.open('r+b') as f:
        cluster=3
        for i,(filename,data) in enumerate(sorted(files.items()),1):
            p=Path(filename)
            assert len(data)>0 and len(p.stem)<=8 and len(p.suffix)<=4
            name=p.stem.ljust(8)+p.suffix[1:].ljust(3)
            entry=struct.pack('<11sB14xHI',name.encode(),32,cluster,len(data))
            f.seek(root+32*i)
            f.write(entry)
            for j in range(0,len(data),32768):
                link=cluster+1 if j+32768<len(data) else 0xfffffff
                for off in (fat1,fat1+size):
                    f.seek(off+4*cluster)
                    f.write(struct.pack('<I',link))
                f.seek(root+32768*(cluster-2))
                f.write(data[j:j+32768])
                cluster+=1
        for n in [1,7]:
            f.seek((create_sd.START+n)*512+488)
            f.write(struct.pack('<II',info['clusters']-cluster+2,cluster))
    return info


