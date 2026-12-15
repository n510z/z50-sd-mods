"""Exercise the native entry before any call to the parser, with physical WQ startup data."""
from pathlib import Path
import json,struct
from test_menu import Lab,raw,sha,symbols
from test_library import menus,PC,FRAME,SETUP,REQ,tile

HOME=Path(__file__).resolve().parent
NKA=0xd0395ee0
RUN=0x314e5552
cold=json.loads((HOME.parent/'sd-menu-wq/report/usb-wq-first.json').read_bytes())['state'][:6]
wq=sha(raw)=='73a948df96f7577aed18de37d8c53d53bfe6cd6c17c55e181c86d8d30ee5bea6'

def fresh(words):
    m=Lab()
    m.files.update({'A:\\'+p.name:p.read_bytes() for p in (HOME/'out/library').iterdir() if p.is_file()})
    mount=menus(m)
    m.u.mem_write(NKA,struct.pack('<6I',*words))
    return m,mount

def test_cold_entry():
    report=dict(sha256=sha(raw),method='Unicorn, physical WQ state before first SD read, mocked OS, files, Nikon UI',cold=cold)
    m,mount=fresh(cold)
    names=mount(SETUP)
    assert list(names)==([] if wq else ['SD ADD-ONS','APPS','GAMES','MY TOOLS','LIVE GUIDES'])
    assert list(struct.unpack('<4I',m.u.mem_read(NKA,16)))==cold[:4]
    report['initial']=list(names)
    if wq:
        m.word(NKA,0)
        assert len(mount(SETUP))==5
    else:
        for flag in (0,0x55555555,0x5555d555,0xffffffff):
            m,mount=fresh([flag]+cold[1:])
            assert list(mount(PC))==['SD PICTURE CONTROL','MY LUTS']
            p=m.word(NKA+20)
            for _ in range(4):
                assert len(mount(SETUP))==5 and m.word(NKA+20)==p
            events=mount(FRAME)
            m.call(events['OG 25P - 144 / 120'])
            assert m.sets[-1]==(2,5,0)
            before=list(m.sets)
            m.word(NKA,RUN)
            m.call(events['UHD 30P'])
            assert m.sets==before
            m.word(NKA,0)
            m.call(mount(SETUP)['SD ADD-ONS'])
            assert m.word(REQ)==0x53440000
        m,mount=fresh([RUN]+cold[1:])
        assert not mount(SETUP)
        assert list(struct.unpack('<6I',m.u.mem_read(NKA,24)))==[RUN]+cold[1:]
        m.word(NKA,0)
        assert len(mount(SETUP))==5
        m,mount=fresh(cold)
        for off,val in [(0x110,1),(0x200,0x300004),(0x204,(480<<16)|720),(0x240,768),(0x250,768),
                        (0x260,0),(0x210,0xf1fe2c00),(0x220,0xf2110000)]:
            m.word(0x20144000+off,val)
        tile(m,True)
        m.word(REQ,0)
        m.word(NKA,RUN)
        tile(m,False)
        report.update(native_reentry=True,active_loader_blocked=True,first_i=True,frame_before_first_task=True)
    report['passed']=True
    (HOME/'report'/('cold-entry-wq.json' if wq else 'cold-entry-wu.json')).write_text(json.dumps(report,indent=2))
    print(report,flush=True)
if __name__=='__main__':test_cold_entry()
