"""WY ARM package integration. Mock SD, RTOS, LCD, keys and Nikon menu initializers."""
import binascii
import json
import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC, UC_ARM_REG_LR
from test_menu import HERE, BASE, raw, sha, tmp, symbols



LIB = HERE / 'out/library'
A = 'A:\\'
REQ = 0xd0395eec
NAMES = 0xc201d9cc
PC, FRAME, SETUP = (
    (0x1067db70, 0xc187c040, 0x1042d422),
    (0x1067d8b4, 0xc187bd58, 0x10428768),
    (0x1067e818, 0xc187d0d8, 0x1046e3a6),
)
VIDEO=(0x1067d878,0xc187bcf8,0x1042b6c8)
LUT = 'SEA GLASS'
MODE = 'OG 25P - 132 / 104'


def firmware_word(address):
    return struct.unpack_from('<I', raw, address-BASE)[0]


def menus(m):
    """Patch only service stubs in the VM. Read menu initializers from WX or WY."""
    u = m.u
    def map_pages(start, size):
        for x in range(start & ~4095, start+size, 4096):
            if any(lo <= x <= hi for lo, hi, _ in u.mem_regions()):
                continue
            u.mem_map(x, 4096)
            if BASE <= x < BASE+len(raw):
                u.mem_write(x, raw[x-BASE:x-BASE+4096])

    tables = {}
    for slot, ctx, old in (PC, FRAME, SETUP, VIDEO):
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

    for addr in (0x10413658, 0x11e179ec, 0x10397224, 0x10382b14, PC[2], FRAME[2], SETUP[2], VIDEO[2]):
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


