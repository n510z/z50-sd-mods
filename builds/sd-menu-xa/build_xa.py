from pathlib import Path
import struct,hashlib,binascii,sys,tempfile,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WY=HERE.parent/'sd-menu-wz'
SOURCE=WY/'out/EG1630WZ.BIN'
FW=HERE/'out/EG1630XA.BIN'
BASE=0x10020000
SLOT=0x11387ff0
def sha(b):return hashlib.sha256(b).hexdigest()
def build():
    assert __debug__
    sys.path.insert(0,str(ROOT/'emulator/tools'))
    import build_nka as gcc
    b=SOURCE.read_bytes()
    assert sha(b)=='09a518585368e8252f4bfbeb6ed5a0b40c52593243880d808052d016a0dc7481' and not binascii.crc_hqx(b,0)
    assert struct.unpack_from('<I',b,SLOT-BASE)[0]==0x1053d677
    records=[struct.unpack_from('<I',b,0x1138a154-BASE+28*j)[0] for j in range(162)]
    assert all(records[:-1]) and not records[-1] and 0xfeed not in records
    body=bytearray(b[:-2])
    start=BASE+len(body)
    with tempfile.TemporaryDirectory() as td:
        elf=gcc.link([HERE/'xa.c'],gcc.LOADER_LD,{'BASE':hex(start)},'xa_usb',Path(td),'xa',flags=['-mno-unaligned-access'])
        assert not any((elf.section(k) or {}).get('size') for k in ('.data','.bss'))
        fn=elf.symbols['xa_usb']
        assert fn&1 and elf.section('.text')['addr']==start
        body.extend(elf.bytes('.text'))
    struct.pack_into('<I',body,SLOT-BASE,fn)
    body.extend(bytes(-len(body)%4))
    body.extend(struct.pack('>H',binascii.crc_hqx(body,0)))
    assert BASE+len(body)<0x11e20000 and binascii.crc_hqx(body,0)==0
    assert body[:SLOT-BASE]==b[:SLOT-BASE] and body[SLOT-BASE+4:len(b)-2]==b[SLOT-BASE+4:-2]
    meta=dict(sha256=sha(body),wz_sha256=sha(b),length=len(body),usb=hex(fn),start=hex(start),slot=hex(SLOT),camera_verified=False,crc16=0)
    FW.write_bytes(body)
    FW.with_suffix('.json').write_text(json.dumps(meta,indent=2))
    print(meta)
if __name__=='__main__':build()
