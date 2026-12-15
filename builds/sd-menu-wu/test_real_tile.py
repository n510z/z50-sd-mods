"""Replay the measured WP movie i-tile and LCD descriptors with synthetic NV12 on ARM."""
import json
import sys
from pathlib import Path
from test_library import menus, REQ, firmware_word
from test_menu import sha, raw
from test_live import setup, LCD
import numpy as np

HERE=Path(__file__).resolve().parent
def test_real_tile():
    wp=sha(raw)=='c3c1d812002f393b64ae4bb330c3fdeb4ef589f03d55d7a5dc9afe9826ffbb2d'
    report=json.loads((HERE.parent/'sd-menu-wo/report/usb-wp-i.json').read_text())
    pairs=[tuple(int(s,16) for s in pair) for pair in report['planes']]
    assert len(pairs)==4
    m,yy,c=setup()
    menus(m)
    for addr,value in [(0xc182c574,3),(0xc182c324,0x3500),(0xc202a9d8,0xc0002),
                       (0xc18326f8,0),(0xc202ac4c,0x10006)]:
        m.word(addr,value)
    def click(y,uv,expected,h=480,stride=768):
        m.word(LCD+0x204,(h<<16)|720)
        m.word(LCD+0x210,y)
        m.word(LCD+0x220,uv)
        m.word(LCD+0x240,stride)
        assert m.call(firmware_word(0x11117238))==(0 if expected else 77)
        assert m.word(REQ)==(0x3145564c if expected else 0)
        m.word(REQ,0)
    for j,(y,uv) in enumerate(pairs):
        click(y,pairs[(j+1)%4][1],False)
        click(y,uv,False,stride=800)
        click(y,uv,False,h=452)
        click(y,uv,not wp,h=404)
        click(y,uv,not wp)
    click(0xf1000000,0xf112d400,False)
    out=dict(sha256=sha(raw),pairs=report['planes'],fixture='ARM Unicorn, real LCD register values, synthetic gradient, stubbed OS and Nikon tasks',route='Nikon' if wp else 'SD Live',bad_frames_rejected=True)
    if not wp:
        y,uv=pairs[0]
        a=np.resize(yy,(480,768)).tobytes()
        b=np.resize(c,(240,768)).tobytes()
        for addr,buf in [(y,a),(uv,b)]:
            m.u.mem_map(addr&~4095,0x60000)
            m.u.mem_write(addr,buf)
        click(y,uv,True)
        m.word(REQ,0x3145564c)
        assert m.menu('right','@z50-arctic','up','@z50-original','ok')==0
        assert 'ARCTIC' in m.shots['@z50-arctic'][0]
        assert 'ORIGINAL' in m.shots['@z50-original'][0]
        assert m.word(m.word(0xd0395ef4)+2676)
        assert m.u.mem_read(y,len(a))==a and m.u.mem_read(uv,len(b))==b
        out.update(preview='ARCTIC',compare='ORIGINAL',confirmed=True,source_unchanged=True)
    out['passed']=True
    print(out,flush=True)
    (HERE/'report'/('real-tile-wp.json' if wp else 'real-tile-wu.json')).write_text(json.dumps(out,indent=2))
if __name__=='__main__':test_real_tile()
