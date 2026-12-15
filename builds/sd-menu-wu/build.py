"""S156 / WO camera-targeted SD MOD candidate. No transport or installation."""
import binascii
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'emulator/tools'))
import build_nka as gcc
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

SOURCE = ROOT / 'mv10/apps/out/usbw/EG1630WO.BIN'
EXPECTED = '39cbfe04bd0a0e62532451f4b7f46474e18b74784a306b267575ce4f44d511ac'
BASE = 0x10020000
OUT = HERE / 'out'
EG = OUT / 'EG1630WU.BIN'
CARD = HERE / 'card'
LUT = ROOT / 'mv10/apps/lutlab/LUT'
sha = lambda b: hashlib.sha256(b).hexdigest()


def build():
    raw = SOURCE.read_bytes()
    if sha(raw) != EXPECTED or binascii.crc_hqx(raw, 0):
        raise ValueError('S156 fingerprint/CRC')
    image = bytearray(raw[:-2])
    image.extend(bytes(-len(image) % 4))
    start = BASE + len(image)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        data = (LUT/'STOCK.NKC').read_bytes()
        assert len(data) == 1252 and data[:4] == b'NKC1'
        (work/'stock.h').write_text('static const uint16_t stock[205] = {' +
                                    ','.join(map(str, struct.unpack_from('<205H',data,16)))+'};')
        names = ['sd_menu','sd_rate','sd_tone','sd_display','sd_read_menu','sd_apply','sd_picture','sd_rgb16','sd_live','sd_pc_i','sd_live_keys','sd_tile_ok','sd_mount','sd_invoke','sd_video','sd_photo','sd_setup','sd_pc_page','sd_grid_tick','sd_menu_event','sd_frame_page','sd_hue_entry','sd_hue','sd_direct','sd_g_entry']
        elf = gcc.link([HERE/'menu.c'], gcc.LOADER_LD, {'BASE':hex(start)}, names[0],
                       work, 'menu', flags=['-mno-unaligned-access','-I'+str(work), *['-Wl,-u,'+k for k in names]])
        for section in ('.bss','.data'):
            if (elf.section(section) or {}).get('size'):
                raise ValueError('RAM data in ROM extension')
        assert elf.section('.text')['addr'] == start
        symbols = {k:elf.symbols[k] for k in names}
        for local in ('effects_choose',):
            if local in elf.symbols: symbols[local]=elf.symbols[local]
        image.extend(elf.bytes('.text'))
    import capstone
    dis=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
    # ELF ARM mapping symbols distinguish $t code from $d literal pools.
    # Scanning constants as Thumb both misreports addresses and can desync
    # the next real instruction. Require a complete disassembly of each run.
    text_idx=elf.sections.index(elf.section('.text'))
    marks={}
    for sym in elf.sections:
        if sym['type']!=2:continue
        strings=elf.sections[sym['link']]['offset']
        for k in range(sym['offset'],sym['offset']+sym['size'],16):
            ix,addr,_,_,_,section=struct.unpack_from('<IIIBBH',elf.data,k)
            if section!=text_idx or not ix:continue
            typ=elf.data[strings+ix:strings+ix+2]
            if typ not in (b'$a',b'$d',b'$t'):continue
            assert marks.setdefault(addr,typ)==typ
    points=sorted(marks)+[BASE+len(image)]
    assert points[0]==start and marks[start] in (b'$t',b'$a')
    exclusive=[]
    checked=0
    starts=set()
    for a,b in zip(points,points[1:]):
        if marks[a]==b'$d':continue
        dis.mode=capstone.CS_MODE_THUMB if marks[a]==b'$t' else capstone.CS_MODE_ARM
        pos=a
        for i in dis.disasm(bytes(image[a-BASE:b-BASE]),a):
            assert i.address==pos
            starts.add(pos)
            pos+=i.size
            if i.mnemonic.startswith(('ldrex','strex','clrex','ldaex','stlex')):exclusive.append(i.address)
        assert pos==b,(hex(pos),hex(b))
        checked+=b-a
    assert all((p&~1) in starts for p in symbols.values()) and checked>12000
    if exclusive:raise ValueError(('exclusive access',list(map(hex,exclusive))))
    edits = []
    def patch(addr, old, new):
        offset = addr-BASE
        if image[offset:offset+len(old)] != old or len(old) != len(new):
            raise ValueError(hex(addr))
        image[offset:offset+len(old)] = new
        edits.append(dict(address=hex(addr),before=old.hex(),after=new.hex()))
    # app_task in S144. Keep its movie gate, task, stop flag, and the NKA ABI.
    branch = Ks(KS_ARCH_ARM, KS_MODE_THUMB).asm('bl %#x' % (symbols['sd_menu'] & ~1), 0x11e179c8)[0]
    patch(0x11e179c8, bytes.fromhex('fff70eff'), bytes(branch))
    patch(0x11e17d40,b'Apps: SNAKE.NKA\0',b'SD MENU'.ljust(16,b'\0'))
    def jump(at, before, name):
        # Thumb literal PC is aligned down. At 2 mod 4 add a NOP before the word.
        ins = bytes.fromhex('dff800f0' if at%4==0 else 'dff804f000bf')
        patch(at,bytes.fromhex(before),ins+struct.pack('<I',symbols[name]))
    assert raw[0x100e1cd8-BASE:0x100e1cfa-BASE].hex()=='d5f868805fea08000bd0002658f826201ab13146204631f03ff8761cf6b2162ef4d3'
    assert struct.unpack_from('<22I',raw,0x1062acf0-BASE)==tuple(0x20381400+64*i for i in range(22))
    jump(0x100e19f2,'2de9f0410d4604464ff0','sd_direct')
    assert raw[0x100e19fc-BASE:0x100e19fe-BASE]==bytes.fromhex('0007')
    jump(0x100e1c98,'696d204600f07dfd','sd_g_entry')
    jump(0x100e1ce4,'58f826201ab13146','sd_hue_entry')
    jump(0x1038449a,'2de9f041044699f0f8fd','sd_menu_event')
    jump(0x103543c4,'dff800f0816ae111','sd_rate')
    jump(0x100e271e,'70b50c00054638d02368','sd_tone')
    jump(0x1024b1aa,'e06902f140031df0d7f8','sd_display')
    # APPLV scene 1 and 29 use the same object. Only scene 1 consumes
    # the i key. Validate the tile dispatch and scatter source on S144.
    assert struct.unpack_from('<II',raw,0x1111680c-BASE+6*8)==(6,0x3e)
    assert struct.unpack_from('<II',raw,0x11116f54-BASE+0x3e*8)==(0x3e,0x13)
    assert struct.unpack_from('<I',raw,0x10397580-BASE)[0]==0x100008
    assert raw[0x10312400-BASE]==(0x10312462-0x103123fe)//2
    addr=0x11d0d614+0xc1831ba0-0xc1800000+0x14
    patch(addr,struct.pack('<I',0x10382b15),struct.pack('<I',symbols['sd_pc_i']))
    assert struct.unpack_from('<II',raw,0x11117234-BASE)==(0x1b,0x10397225)
    patch(0x11117238,struct.pack('<I',0x10397225),struct.pack('<I',symbols['sd_tile_ok']))
    for addr,old,name in [(0x1067d8b4,0x11e17d85,'sd_frame_page'),(0x1067d878,0x1042b6c9,'sd_video'),(0x1067cb30,0x1043e417,'sd_photo'),
                          (0x1067e818,0x1046e3a7,'sd_setup'),(0x1067db70,0x1042d423,'sd_pc_page')]:
        patch(addr,struct.pack('<I',old),struct.pack('<I',symbols[name]))
    ins=Ks(KS_ARCH_ARM, KS_MODE_THUMB).asm('mov r0,r7; bl %#x; nop'%(symbols['sd_invoke']&~1),0x11e17978)[0]
    patch(0x11e17978,bytes.fromhex('11485a465946b847'),bytes(ins))
    image.extend(struct.pack('>H',binascii.crc_hqx(image,0)))
    assert not binascii.crc_hqx(image,0) and BASE+len(image)<0x12000000
    gcc.APPS['level']=([HERE/'level.c'],'level_main','LEVEL')
    app, _ = gcc.build_app('level')
    OUT.mkdir(exist_ok=True)
    (CARD/'LEVEL.NKA').write_bytes(app)
    for fname in ('LOG10.NKC','LOG12.NKC','CINE.NKC','WARM.NKC'):
        (CARD/fname).write_bytes((LUT/fname).read_bytes())
    from pack_cube import pack
    for stem in ('SUNSET','ARCTIC'):
        (CARD/(stem+'.Z3D')).write_bytes(pack(LUT/(stem+'.cube')))
    # The original three GDE files are authored data, not generated by guides.py.
    import zipfile
    archive=HERE.parent/'sd-menu-mod/out/Z50-MOD-card.zip'
    if sha(archive.read_bytes())!='13c1a4ab46de3b1f38cf6eec83fb210a2cd7cc19c3ec7674a35de1b41022858f':
        raise ValueError('Reference SD MOD 1.2 missing')
    with zipfile.ZipFile(archive) as z:
        for name in ['GOLD.GDE','FRAME.GDE','THIRDS.GDE']:
            path=CARD/name
            if not path.exists():path.write_bytes(z.read(name))
            assert path.read_bytes()==z.read(name)
    import guides
    guides.generate()
    from looks import generate
    generate()
    src=ROOT/'mv10/apps/nes146/nes'
    with tempfile.TemporaryDirectory() as d:
        main=Path(d)/'dendy.c'
        nes=(src/'nes_main.c').read_text()
        assert nes.count('    scan();')==1
        nes=nes.replace('    scan();','''
    int direct=(argc==1 && arg);
    if (direct) { game_count=1; put(games[0],PATH_BYTES,arg); }
    else scan();''')
        nes=nes.replace('int32_t game = list(api, &s);','int32_t game = direct ? 0 : list(api, &s); direct=0;')
        main.write_text(nes)
        gcc.APPS['dendy']=([main,src/'nes_core.c'],'nes_main','DENDY',['-O2','-iquote',str(src)])
        (CARD/'DENDY.NKA').write_bytes(gcc.build_app('dendy')[0])
    sys.path.insert(0,str(ROOT/'emulator/tools/nka/nes'))
    import testrom
    (CARD/'SCROLL.NES').write_bytes(testrom.build())
    report=dict(source_sha256=EXPECTED, sha256=sha(image), bytes=len(image), crc_residue=0,
                camera_verified=False, symbols=symbols, edits=edits,
                card={p.name:sha(p.read_bytes()) for p in CARD.iterdir() if p.is_file()})
    # Every change must match the S156 input, including bytes outside the edit list.
    ref=bytearray(raw[:-2])
    declared=[]
    for e in edits:
        offset=int(e['address'],16)-BASE
        b=bytes.fromhex(e['before'])
        assert ref[offset:offset+len(b)]==b
        ref[offset:offset+len(b)]=bytes.fromhex(e['after'])
        declared.extend(hex(BASE+offset+i) for i in range(len(b)) if b[i]!=ref[offset+i])
    assert ref==image[:len(ref)] and len(declared)==len(set(declared))
    assert BASE+len(image)<0x11e20000
    report.update(source_path=str(SOURCE),step='SD MOD WU cold start S156 derivative',
                  changed_offsets=declared,append_address=hex(start),appended_bytes=len(image)-len(raw),
                  exclusive_sites=exclusive,checked_arm_and_thumb_bytes=checked,offset_space='decoded_eg_module',
                  limitations=['Unverified physical camera','3D cube for picker and RGB16. Movie uses relative D4P or H32 at Nikon upload','LOG and LCD tables unverified in camera'])
    EG.write_bytes(image)
    EG.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['sha256'], len(image), symbols)


if __name__ == '__main__':
    build()
