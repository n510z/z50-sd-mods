"""Reproduce the physical Z50 RAM pair in either ARM build without touching USB."""
from pathlib import Path
import sys, json, binascii
from test_menu import Lab, state, sha, raw, HERE
from test_mods import labels
def probe():
    observed=(0x55554555,0x55555555)
    data=json.loads((HERE.parent/'sd-menu-wo/report/usb-wp-init.json').read_text())
    assert tuple(data['before'][4:])==observed
    wp=sha(raw)=='c3c1d812002f393b64ae4bb330c3fdeb4ef589f03d55d7a5dc9afe9826ffbb2d'
    assert binascii.crc_hqx(raw,0)==0
    result=dict(sha256=sha(raw),model='Unicorn ARM with mock SD, RTOS and Nikon services',cases=[])
    # WV: 2026-12-15 the camera (WU installed) came up with d55d654c 5ddcdd7d,
    # 7/8 bits from 0x55555555, and WU refused every add-on. Only our own tag
    # with a damaged block and LUTLAB cells are refused now.
    cold=json.loads((HERE.parent/'sd-menu-wu/report/camera-1215/cold-cell.json').read_text())['cell']
    cold=tuple(int(x,16) for x in cold)
    assert cold==(0xd55d654c,0x5ddcdd7d)
    for name,words,ok in [
            ('camera',observed,not wp), ('empty',(0,0),True),
            ('fill',(0x55555555,0x55555555),not wp),
            ('camera-2026-12-15',cold,not wp),
            ('noise-ram-pointer',(0x55555555,0xd5555554),not wp),
            ('noise-unknown',(0x12345678,0x87654321),not wp),
            ('noise-L-unaligned',(0x5555554c,0xc5555555),not wp),
            ('lut1',(0x3154554c,0xc2040000),False),
            ('lut2',(0x3254554c,0xc2040000),False),
            ('lut3',(0x3354554c,0xc2b89030),False),
            ('l4t8',(0x3854344c,0xc2b89030),False),
            ('sdm1-damaged',(0x314d4453,0x5ddcdd7d),False)]:
        m=Lab()
        for i,w in enumerate(words):m.word(state+4*i,w)
        n=m.parse()
        rc=n if n<2**31 else n-2**32
        assert rc==(7 if ok else -32),(name,rc)
        after=m.word(state),m.word(state+4)
        if ok:
            assert after[0]==0x314d4453 and 'SD PICTURE CONTROL' in labels(m)
            for movie in (0,1,0,1):
                m.movie=movie
                assert m.parse()==7 and ('VIDEO PROFILES' in labels(m))==bool(movie)
                assert m.word(state+4)==after[1]
        else:assert after==words
        result['cases'].append(dict(name=name,rc=rc,initial=[hex(i) for i in words]))
    result['passed']=True
    dest=Path(__file__).resolve().parent/'report'/('startup-wp.json' if wp else 'startup-ww.json')
    dest.write_text(json.dumps(result,indent=2))
    print(dest, result['cases'][0],flush=True)
if __name__=='__main__':probe()
