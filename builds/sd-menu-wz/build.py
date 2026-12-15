from pathlib import Path
import json,struct,os,binascii,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'out'
SOURCE=HERE.parent/'sd-menu-wy/wx/EG1630WX.BIN'
EG=OUT/'EG1630WZ.BIN'
CARD=HERE/'kit'
BASE=0x10020000
LUT=ROOT/'mv10/apps/lutlab/LUT'
def sha(x):return hashlib.sha256(x).hexdigest()
SYM=dict(sd_menu=0x11e1cae9,sd_mount=0x11e15179,sd_read_menu=0x11e13b99,sd_tile_ok=0x11e16ea5,sd_pc_i=0x11e16e65,sd_direct=0x11e1bcb9)
EXPECTED='75a1395208dbe7fee99d964452801e35780405432c7f6452f440e92c4adc5198'
if os.getenv('TEST_WX'):
    EG=SOURCE
    CARD=SOURCE.parent
def kit():
    CARD.mkdir(exist_ok=True)
    for p in SOURCE.parent.iterdir():
        if p.suffix not in ('.BIN','.CFG'): (CARD/p.name).write_bytes(p.read_bytes())
    from selective import make_ir
    make_ir(CARD)
    (CARD/'MOD01.Z50').write_bytes((SOURCE.parent/'MOD01.Z50').read_bytes().rstrip()+b'\nmode|OG30|OG 3216x2160 30p\n')
    (CARD/'OG30.LAB').write_bytes(b'WY')
def build():
    if EG == SOURCE or not __debug__: raise RuntimeError("Build requires normal Python mode without TEST_WX")
    import sys,tempfile,capstone
    from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
    sys.path.insert(0,str(ROOT/'emulator/tools'))
    import build_nka as gcc
    b=SOURCE.read_bytes()
    assert sha(b)==EXPECTED and not binascii.crc_hqx(b,0)
    image=bytearray(b[:-2])
    start=BASE+len(image)
    assert start==0x11e1e768
    names=['wy_lv','wy_ready','wy_start','wy_scan','wy_picker','wy_restore','wy_present','wz_publish','wz_route','wz_crc','wz_release','wz_alloc','wz_consume']
    with tempfile.TemporaryDirectory() as d:
        elf=gcc.link([HERE/'wy.c'],gcc.LOADER_LD,{'BASE':hex(start)},names[0],Path(d),'wy',
            flags=['-mno-unaligned-access',*['-Wl,-u,'+k for k in names]])
        assert not any((elf.section(k) or {}).get('size') for k in ('.data','.bss'))
        assert elf.section('.text')['addr']==start
        sy={k:elf.symbols[k] for k in names}
        code=elf.bytes('.text')
        image.extend(code); image.extend(bytes(-len(image)%4))
    cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
    cs.skipdata=True
    assert not any(i.mnemonic.startswith(('ldrex','strex','clrex','ldaex','stlex')) for i in cs.disasm(code,start))
    ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
    edits=[]
    def patch(a,old,new):
        i=a-BASE
        before=bytes.fromhex(old)
        if isinstance(new,str):new=bytes(ks.asm(new,a)[0])
        assert len(before)==len(new) and b[i:i+len(new)]==image[i:i+len(new)]==before,(hex(a),old,new.hex())
        image[i:i+len(new)]=new
        edits.append(dict(address=hex(a),before=old,after=new.hex()))
    for a,old,name in [(0x102f3f84,'19f1c4f9fcf734fe','wy_lv'),(0x102f257c,'81f0faff63f097fc','wy_ready')]:
        patch(a,old,bytes.fromhex('dff800f0')+struct.pack('<I',sy[name]))
    # Add live status and one 768-byte HS snapshot to the resident state. Trial profiles keep their original size.
    patch(0x11e1a4f4,'4ff49b50','mov.w r0,#0x1680')
    patch(0x11e1a506,'4ff49b51','mov.w r1,#0x1680')
    # Movie Picture Control is a base look, not a requirement. Keep WX photo and bad-mode checks.
    patch(0x11e19732,'73b10a4b0b4a','cbz r3,0x11e19752; movs r0,#1; bx lr')
    # Admit MOD01 at the video root. Original set {2,7,10} becomes {1,2,7,10}.
    patch(0x11e152d8,'aa1e082a05d840f22113','subs r2,r5,#1; cmp r2,#9; bhi 0x11e152ea; movw r3,#0x243')
    for addr,old,name in [(0x11e1402c,'06f0d2fb','wy_present'),(0x11e14372,'06f089ff','wy_restore'),
            (0x11e1c91c,'f7f73cf9','wy_picker'),(0x11e15222,'fef7b9fc','wy_scan'),(0x11e1cb44,'f7f728f8','wz_consume')]:
        patch(addr,old,'bl %#x'%(sy[name]&~1))
    for addr,old,name in [(0x11e19b82,'bff35b8f','wz_publish'),(0x11e19b44,'2de9f041','wz_route'),(0x11e197b0,'01444ff0','wz_crc')]:
        patch(addr,old,'b.w %#x'%(sy[name]&~1))
    for addr,old,name in [(0x11e1c934,'d3f8b8309847','wz_release'),(0x11e1cb36,'d4f8b4309847','wz_alloc')]:
        patch(addr,old,'bl %#x; nop'%(sy[name]&~1))
    # Fetch one 33^3 LUT in seven blocks. Keep cancel checks and EOF probe.
    patch(0x11e1a8e8,'b2f5804f28bf4ff48042','cmp.w r2,#0x10000; it hs; movhs.w r2,#0x10000')
    image.extend(struct.pack('>H',binascii.crc_hqx(image,0)))
    assert not binascii.crc_hqx(image,0) and BASE+len(image)<0x11e20000
    meta=dict(sha256=sha(image),source_sha256=sha(b),bytes=len(image),edits=edits,append_address=hex(start),
        symbols={**SYM,**sy,'sd_apply':0x11e149c5},crc_residue=0,camera_verified=False)
    kit()
    EG.write_bytes(image)
    EG.with_suffix('.json').write_text(json.dumps(meta,indent=2))
    print(sha(image),len(image),sy)
if __name__=='__main__':build()

