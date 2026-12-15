"""WV, Unicorn on the built image. Leaving the SD tab with UP/DOWN leaves that key queued for the
suspended Nikon UI task (camera 2026-12-15: UP stuck on PLAYBACK<->SD, DOWN skipped PLAYBACK).
Check the one-shot verdict the app leaves for the hook: pass (continue past SD) or swallow (go back)."""
import json
import struct
from test_mods import *
from test_live import setup
from test_apps_s140 import COLOR

REQ = 0xd0395eec
SD_TABS = 0x54414253
NIKON = 0x5157


def test_tab_keys():
    m, yy, cc = setup()
    u = m.u
    for x in [0x10384000, 0xc1837000, 0xc182c000]:
        if not any(l <= x <= h for l, h, _ in u.mem_regions()):
            u.mem_map(x, 4096)
    u.mem_write(0x1038449a, raw[0x1038449a - BASE:0x103844a4 - BASE])
    m.word(0xc183770c, 0x10002)
    m.word(0xc182c574, 0)
    nikon = []

    def stub(u, addr, size, _):
        u.reg_write(UC_ARM_REG_R0, 0xc183770c if addr == 0x1041e094 else 0)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    for a in [0x1041e094, 0x11e179ec]:
        u.hook_add(UC_HOOK_CODE, stub, None, begin=a, end=a)

    def stock(u, addr, size, _):
        # Nikon's own tab handler (continuation after the relocated prologue push.w {r4-r8,lr}).
        nikon.append(u.reg_read(UC_ARM_REG_R0))
        sp = u.reg_read(UC_ARM_REG_SP)
        regs = struct.unpack('<6I', bytes(u.mem_read(sp, 24)))
        for i, v in enumerate(regs[:5]):
            u.reg_write(UC_ARM_REG_R4 + i, v)
        u.reg_write(UC_ARM_REG_SP, sp + 24)
        u.reg_write(UC_ARM_REG_R0, NIKON)
        u.reg_write(UC_ARM_REG_PC, regs[5])
    u.hook_add(UC_HOOK_CODE, stock, None, begin=0x103844a4, end=0x103844a4)

    original = m.camera_picture

    def highlight(y):
        bg = bytearray(original[0])
        bg[y * 1440 + 8:y * 1440 + 12] = bytes([200, 200, 30, 150])
        m.camera_picture = bytes(bg), original[1]
        u.mem_write(COLOR, bytes(bg))

    def key(code):
        nikon.clear()
        m.word(REQ, 0)
        rc = m.call(0x1038449a, code)
        return 'nikon' if rc == NIKON and nikon else 'sd' if rc == 0 and m.word(REQ) else 'swallow' if rc == 0 else hex(rc)

    out = dict(sha256=sha(raw), model='Unicorn: real sd_menu_event, tabs_open and sd_menu on the WV image; '
               'mock RTOS, OSD, keys; Nikon tab handler 0x103844a4 stubbed as "nikon". Not physical navigation.',
               cases=[])
    entries = {'top': (4, 0x247, SD_TABS + 1), 'bottom': (388, 0x248, SD_TABS + 2)}
    for entry, (y, ekey, req) in entries.items():
        for leave in ('up', 'down'):
            highlight(y)
            m.word(REQ, 0)
            assert m.call(0x1038449a, ekey) == 0 and m.word(REQ) == req, (entry, hex(m.word(REQ)))
            assert m.menu('@wv-' + entry + '-' + leave, leave) == 0
            leak = 0x247 if leave == 'up' else 0x248
            through = (leave == 'up') == (entry == 'top')
            first = key(leak)
            want = 'nikon' if through else 'swallow'
            assert first == want, (entry, leave, first)
            # One-shot: the same key again is handled as before WV.
            second = key(leak)
            normal = 'sd' if leak == ekey else 'nikon'
            assert second == normal, (entry, leave, second)
            out['cases'].append(dict(entry=entry, leave=leave, leaked_key=hex(leak), verdict=first, next_press=second))
    # A stale verdict (key never reached Nikon) expires after 1.5 s.
    highlight(4)
    m.word(REQ, 0)
    assert m.call(0x1038449a, 0x247) == 0
    assert m.menu('up') == 0
    m.clock += 2000
    assert key(0x247) == 'sd'
    out['stale_verdict_ignored'] = True
    # LEFT from the tab focus and MENU leave no verdict.
    for leave in ('left', 'menu'):
        highlight(4)
        m.word(REQ, 0)
        assert m.call(0x1038449a, 0x247) == 0
        assert m.menu(leave) == 0
        assert key(0x247) == 'sd' and key(0x248) == 'nikon', leave
    out['left_menu_no_verdict'] = True
    m.camera_picture = original
    u.mem_write(COLOR, original[0])
    out['passed'] = True
    (HERE / 'report/tab-keys.json').write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    test_tab_keys()
