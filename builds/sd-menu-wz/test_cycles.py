"""Switch through visible profiles on captured, nonidentity Nikon-like HS data."""
from replay import *
from isp import fixture
from collections import Counter
m,_=make(1)
# The base harness only bumps top even on free. Reuse freed same-sized
# allocations in this test, checking the live map on each allocation.
blocks={}
reserve=m.malloc
def recycle(size,limited=True):
    for ptr in blocks.get(size,[]):
        if ptr not in m.live:
            m.u.mem_write(ptr,b'\xa5'*size)
            m.live[ptr]=size
            return ptr
    ptr=reserve(size,limited)
    blocks.setdefault(size,[]).append(ptr)
    return ptr
m.malloc=recycle
up,stock,h=fixture(m)
for i in range(12):
    row=stock[i].astype('i4')+np.arange(32)%15-7
    m.u.mem_write(m.word(h+i*4),(row&4095).astype('<u2').tobytes())
m.word(0xc180afcc,tmp+32)
m.word(0xc180afc8,tmp+64)
m.word(tmp+68,1)
def capture():
    return tuple(bytes(m.u.mem_read(0x20380000+o,n)) for o,n in [(0xb00,20),(0x1400,768),(0x49f0,800),(0x5544,1032)])
def pick(*keys):
    assert click(m)==0
    m.word(0xd0395ee4,0)
    assert m.menu(*keys)==0
    assert not m.position and not m.word(m.word(state+4)+0x1364)
    assert 0x34ec not in m.live.values()
assert m.parse()>0
up()
start=capture()
tests=[]
for i in range(2):
    for ks in [['right']*5,['right'],['right'],['right'],['right'],['right'],['right'],['right']]:
        pick(*ks,'ok')
        d=data(m)
        pre=capture()
        up(0,True,reset=False)
        assert pre==capture(),(d,[j for j,(a,b) in enumerate(zip(pre,capture())) if a!=b])
        tests.append(d['name'])
        if not d['effect']:assert capture()==start
        print(d['name'],d['effect'],flush=True)
    if i==0:heap=Counter(m.live.values())
    else:assert heap==Counter(m.live.values()),(heap,Counter(m.live.values()))
assert not data(m)['effect']
assert set(tests)>={'IRVIBES.Z3D','NORDIC.Z3D','EMBER.Z3D','SILVER.Z3D','ARCTIC.Z3D','SUNSET.Z3D'}
(HERE/'report/wz-cycles.json').write_text(json.dumps(dict(sha256=sha(raw),passed=True,steps=tests,stable_heap=True,nonidentity=True),indent=2))
