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
    for name,words,ok in [
            ('camera',observed,not wp), ('empty',(0,0),True),
            ('fill',(0x55555555,0x55555555),not wp),
            ('foreign',(0x12345678,0x87654321),False),
            ('lut1',(0x3154554c,0xc2040000),False),
            ('lut2',(0x3254554c,0xc2040000),False),
            ('busy',(0x55555555,0xd5555554),False)]:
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
    dest=Path(__file__).resolve().parent/'report'/('startup-wp.json' if wp else 'startup-wu.json')
    dest.write_text(json.dumps(result,indent=2))
    print(dest, result['cases'][0],flush=True)
if __name__=='__main__':probe()
