"""WU ARM package integration. Mock SD, RTOS, LCD, keys and Nikon menu initializers."""
import binascii
import json
import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC, UC_ARM_REG_LR
from test_menu import HERE, BASE, raw, sha, tmp, symbols
from test_mods import apply, labels, row
from test_live import setup, enter, Y, UV

LIB = HERE / 'out/library'
A = 'A:\\'
REQ = 0xd0395eec
NAMES = 0xc201d9cc
PC, FRAME, SETUP = (
    (0x1067db70, 0xc187c040, 0x1042d422),
    (0x1067d8b4, 0xc187bd58, 0x11e17d84),
    (0x1067e818, 0xc187d0d8, 0x1046e3a6),
)
LUT = 'SEA GLASS'
MODE = 'OG 25P - 132 / 104'


def firmware_word(address):
    return struct.unpack_from('<I', raw, address-BASE)[0]


def menus(m):
    """Patch only service stubs in the VM. Read menu initializers from WR."""
    u = m.u
    def map_pages(start, size):
        for x in range(start & ~4095, start+size, 4096):
            if any(lo <= x <= hi for lo, hi, _ in u.mem_regions()):
                continue
            u.mem_map(x, 4096)
            if BASE <= x < BASE+len(raw):
                u.mem_write(x, raw[x-BASE:x-BASE+4096])

    tables = {}
    for slot, ctx, old in (PC, FRAME, SETUP):
        rom = 0x11d8936c+ctx-0xc187bd58
        map_pages(ctx, 24)
        map_pages(rom, 24)
        u.mem_write(ctx, raw[rom-BASE:rom-BASE+24])
        stock = m.word(ctx+20) & 65535
        tables[slot] = rom, stock
        for offset, width in [(12, 28), (16, 4)]:
            map_pages(m.word(rom+offset), stock*width)
    for i in range(16):
        ptr = m.malloc(52)
        u.mem_write(ptr, bytes(52))
        m.word(NAMES+12*(0x42+i), ptr)
    for addr in (0xc182c574, 0xc18326f8, 0xc202ac4c):
        map_pages(addr, 32)

    def stub(u, addr, size, data):
        if addr == 0x10413658:
            src, slot = u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1)
            assert 0x42 <= slot < 0x52
            text = bytes(u.mem_read(src, 26)).split(b'\0')[0]
            u.mem_write(m.word(NAMES+12*slot), text+b'\0')
        u.reg_write(UC_ARM_REG_R0, 0 if addr == 0x11e179ec else 77)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for addr in (0x10413658, 0x11e179ec, 0x10397224, 0x10382b14, PC[2], FRAME[2], SETUP[2]):
        map_pages(addr, 4)
        u.hook_add(UC_HOOK_CODE, stub, None, begin=addr, end=addr)

    def mount(root):
        slot, ctx, old = root
        rom, stock = tables[slot]
        m.word(tmp+40, ctx)
        assert m.call(firmware_word(slot), tmp, 37, 0, 0) == 77
        count = m.word(ctx+20) & 65535
        assert stock <= count <= stock+11
        for offset, width in [(12, 28), (16, 4)]:
            assert u.mem_read(m.word(rom+offset), stock*width) == u.mem_read(m.word(ctx+offset), stock*width)
        events = {}
        for i in range(stock, count):
            label = m.word(m.word(ctx+12)+28*i)
            name = bytes(u.mem_read(m.word(NAMES+12*label), 26)).split(b'\0')[0].decode()
            events[name] = m.word(m.word(m.word(ctx+16)+4*i)+196)
        assert len(events) == count-stock
        return events
    return mount


def tile(m, expected):
    """Supply APPLV's movie tile context, call the patched OK entry, no manual request."""
    assert m.movie
    m.word(0xc182c574, 3)
    m.word(0xc182c324, 0x3500)
    m.word(0xc202a9d8, 2)
    m.word(0xc18326f8, 1)
    m.u.mem_write(0xc202ac4c+2, b'\x06\x00')
    assert m.call(firmware_word(0x11117238)) == (0 if expected else 77)
    assert m.word(REQ) == (0x3145564c if expected else 0)


def cfg(m, generation, mask):
    bank = 'A' if generation & 1 else 'B'
    data = m.written[A+'Z50'+bank+'.CFG']
    assert len(data) == 32
    assert struct.unpack_from('<III', data) == (0x3150465a, generation, mask)
    assert struct.unpack_from('<I', data, 28)[0] == binascii.crc32(data[:28])


def boot(files, movie, prefs=None):
    m, yy, uv = setup()
    m.files.update(files)
    m.files.update(prefs or {})
    m.movie = movie
    assert m.parse() >= 1
    return m, menus(m), yy, uv


def picker(m, tag, enabled):
    # The photo test exercises the picker directly. No claim about a photo i tile.
    keys = ['left', '@'+tag, 'ok' if enabled else 'menu']
    if m.movie:
        tile(m, True)
        assert m.menu(*keys) == 0
    else:
        assert enter(m, '', *keys) == 0
    title = m.shots['@'+tag][0]
    assert (LUT if enabled else 'SILVER MONO') in title, title
    state = m.word(0xd0395ef4)
    assert bool(m.word(state+2676)) == enabled
    if enabled:
        assert m.u.mem_read(state+2680, 10) == b'LUT01.Z3D\0'
    return title.strip()


def exercise(files, movie):
    tag = 'library-' + ('movie' if movie else 'photo')
    m, mount, yy, uv = boot(files, movie)
    assert 'MY TOOLS' in mount(SETUP)
    assert 'MY LUTS' in labels(m)
    assert row(m, 'SQUARE FRAME 16X9') and row(m, 'RGB RAMPS')
    events = mount(PC)
    assert list(events) == ['SD PICTURE CONTROL', 'MY LUTS']
    m.call(events['MY LUTS'])
    assert m.word(REQ) == 0x5344000a
    assert m.menu('@'+tag+'-native', 'menu') == 0
    assert LUT in m.shots['@'+tag+'-native'][3]
    before = picker(m, tag+'-on', True)
    # SETTINGS -> last item -> OK. This also checks immediate repopulation.
    m.call(mount(SETUP)['SD ADD-ONS'])
    assert m.menu('up', 'ok', '@'+tag+'-saved', 'menu') == 0
    assert 'SAVED' in m.shots['@'+tag+'-saved'][13]
    cfg(m, 1, 1 << 10)
    assert not m.word(m.word(0xd0395ef4)+2676)
    assert 'MY LUTS' not in mount(PC) and 'MY TOOLS' in mount(SETUP)
    assert m.u.mem_read(Y, yy.size) == yy.tobytes() and m.u.mem_read(UV, uv.size) == uv.tobytes()
    fresh, remount, _, _ = boot(files, movie, m.written)
    assert 'MY LUTS' not in labels(fresh) and 'MY LUTS' not in remount(PC)
    disabled = picker(fresh, tag+'-off', False)
    apply(fresh, 'MY LUTS')
    cfg(fresh, 2, 0)
    assert 'MY LUTS' in remount(PC)
    banks = {**m.written, **fresh.written}
    back, native, _, _ = boot(files, movie, banks)
    assert 'MY LUTS' in native(PC)
    assert picker(back, tag+'-restored', True) == before
    apply(back, 'MY TOOLS')
    assert 'MY TOOLS' not in native(SETUP) and 'MY LUTS' in native(PC)
    apply(back, 'ALL ADD-ONS')
    assert not native(PC) and list(native(SETUP)) == ['SD ADD-ONS']
    if movie:
        tile(back, False)
    apply(back, 'ALL ADD-ONS')
    assert 'MY TOOLS' not in native(SETUP) and 'MY LUTS' in native(PC)
    # Simulate a torn newest bank and verify the prior OFF survives.
    banks[A+'Z50B.CFG'] = banks[A+'Z50B.CFG'][:15]
    recovered, native, _, _ = boot(files, movie, banks)
    assert 'MY LUTS' not in native(PC) and 'MY TOOLS' in native(SETUP)
    return dict(native=list(events), picker=[before, disabled, before],
                entry='APPLV movie tile OK callback' if movie else 'direct LIVE request',
                cfg='A off, B on, torn B falls back to A', all_off_and_back=True,
                active_lut_released=True, source_unchanged=True)


def profiles(files, alt):
    files = {**files, A+'MOD08.Z50': alt}
    photo, mount, _, _ = boot(files, 0)
    assert not mount(FRAME) and 'MY VIDEO' not in labels(photo)
    m, mount, _, _ = boot(files, 1)
    events = mount(FRAME)
    assert len(events) == 5 and list(events)[-1] == MODE
    m.call(events[MODE])
    assert m.sets[-1] == (2, 5, 0)
    rates = m.rates()[-2:]
    assert rates == (132000000, 104000000)
    apply(m, 'MY VIDEO')
    cfg(m, 1, 1 << 8)
    assert m.rates()[-2:] != rates and len(mount(FRAME)) == 4
    fresh, mount, _, _ = boot(files, 1, m.written)
    assert MODE not in mount(FRAME)
    apply(fresh, 'MY VIDEO')
    cfg(fresh, 2, 0)
    callback = mount(FRAME)[MODE]
    invalid = alt.replace(b'OG25:', b'SQUARE:')
    assert invalid != alt
    fresh.files[A+'MOD08.Z50'] = invalid
    fresh.call(callback)
    assert not fresh.sets
    assert len(mount(FRAME)) == 4 and 'MY VIDEO' not in labels_after_read(fresh)
    assert fresh.word(fresh.p+256+128*20+10*1026+8) & (1 << 8)
    fresh.files[A+'MOD08.Z50'] = alt
    assert MODE in mount(FRAME)
    return dict(movie=list(events), photo=[], rates_bps=rates,
                disabled_persisted=True, rejected=['SQUARE', 'stale OK'])


def labels_after_read(m):
    assert m.parse() > 0
    return labels(m)


def availability(files):
    m, mount, _, _ = boot(files, 1)
    for slot, source, title in (('LUT02.Z3D', 'LUT01.Z3D', 'LUT 02'),
                                ('GRID02.GDE', 'GRID01.GDE', 'GRID 02'),
                                ('APP02.NKA', 'APP01.NKA', 'APP 02'),
                                ('GAME01.NES', 'SCROLL.NES', 'GAME 01')):
        m.files[A+slot] = m.files[A+source]
        assert m.parse() > 0
        assert row(m, title) >= 11
        del m.files[A+slot]
        assert m.parse() > 0
        try:
            row(m, title)
        except KeyError:
            continue
        raise AssertionError(title)
    del m.files[A+'LUT01.Z3D']
    assert 'MY LUTS' not in mount(PC)
    # Conflict simulation. WS refuses to steal an occupied label even if parsed.
    m.files[A+'LUT01.Z3D'] = files[A+'LUT01.Z3D']
    p = m.word(NAMES+12*(0x42+10))
    m.u.mem_write(p, b'BUSY\0')
    assert 'MY LUTS' in labels_after_read(m) and 'MY LUTS' not in mount(PC)
    assert m.u.mem_read(p, 5) == b'BUSY\0'
    m.u.mem_write(p, b'\0')
    assert 'MY LUTS' in mount(PC)
    return dict(drop_in_and_remove=['Z3D', 'GDE', 'NKA', 'NES'],
                busy_label='suppressed, restored on next mount with empty label')


def test_library():
    files = {A+p.name: p.read_bytes() for p in LIB.iterdir() if p.is_file()}
    alt = (LIB/'video/MOD08.Z50').read_bytes()
    out = dict(sha256=sha(raw), fixture='WU Unicorn, mock SD, keys, LCD, OS, Nikon settings, label slots and UI services. Not physical camera navigation or recording.',
               files={k[3:]: sha(v) for k,v in sorted(files.items())},
               alternate=sha(alt))
    for name, check in [('availability', lambda: availability(files)),
                        ('profiles', lambda: profiles(files, alt)),
                        ('movie', lambda: exercise(files, 1)),
                        ('photo', lambda: exercise(files, 0))]:
        out[name] = check()
        print(name, out[name], flush=True)
    out['passed'] = True
    (HERE/'report/library-test.json').write_text(json.dumps(out, indent=2)+'\n')


if __name__ == '__main__':
    test_library()
