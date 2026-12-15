"""Additional WZ regression tests. Original ARM code, stub RTOS and MMIO."""
from replay import *
from isp import fixture
from test_wz import originals,launch
from selective import coeff
from fit_sectors import predict,samples
from direct4 import decode
import binascii
log=dict(sha256=sha(raw),tests={},fixture='Unicorn and model predictions, no physical WZ test')
def mark(k,v=True):
    print(k,v,flush=True)
    log['tests'][k]=v
def camera(warm=False):
    m,_=make(1)
    upload,hs,h=fixture(m)
    if warm:assert m.parse()>0
    upload()
    m.word(0xc180afc8,tmp+32)
    return m,upload
def hs(m):return bytes(m.u.mem_read(0x20381400,768))
def tables(m):
    return tuple(bytes(m.u.mem_read(0x20380000+o,n)) for o,n in [(0xb00,20),(0x1400,768),(0x49f0,800),(0x5544,1032)])
def pick(m,*keys):
    assert click(m)==0
    m.word(0xd0395ee4,0)
    assert m.menu(*keys)==0 and not m.position
    assert not m.word(m.word(state+4)+0x1364)
def go(m,n,key='ok'):
    pick(m,*(['right' if n>0 else 'left']*abs(n)+[key]))
q=coeff()
target=np.repeat(q&4095,2,axis=0).astype('<u2').tobytes()
for warm in (False,True):
    m,up=camera(warm)
    stock=tables(m)
    go(m,5)
    assert hs(m)==target
    assert data(m)['name']=='IRVIBES.Z3D'
    first=tables(m)
    go(m,1,'menu')
    assert tables(m)==first and data(m)['name']=='IRVIBES.Z3D'
    go(m,-5)
    assert data(m)['effect']==0 and tables(m)==stock
    go(m,5)
    assert tables(m)==first
    up(0,True,reset=False)
    assert tables(m)==first
    go(m,-5)
    assert tables(m)==stock
    mark('IR/cancel/OFF/reselect/config/OFF warm='+str(warm))
m,up=camera(True)
stock=tables(m)
go(m,-1)
assert data(m)['name']=='ARCTIC.Z3D'
before=tables(m)
up(0,True,reset=False)
after=tables(m)
assert before==after,[i for i in range(4) if before[i]!=after[i]]
go(m,1)
assert stock==tables(m)
mark('ARCTIC full vs instant and OFF')
for guard in ('record','wrong_channel','invalid_handle','busy','partial','blank'):
    m,up=camera(guard in ('busy','partial'))
    if guard=='record':m.word(0xc18c0608,0x100)
    if guard=='wrong_channel':m.word(tmp+36,1)
    if guard=='invalid_handle':m.word(0xc180afc8,0xfede0321)
    if guard=='busy':m.word(m.word(m.word(state+4)+0x1334)+0x670,1)
    if guard=='partial':
        d=m.word(m.word(state+4)+0x1334)
        m.word(d+0x664,0x40)
    if guard=='blank':m.u.mem_write(0x20381400,bytes(768))
    before=hs(m)
    go(m,5)
    assert hs(m)==before,guard
    mark('guard '+guard)
m,up=camera(False)
originals(m,'ir')
m.on_wait=None
launch(m)
assert hs(m)==target
mark('saved IR on live IMP0 before menu')
m,up=camera(False)
m.on_wait=None
launch(m)
assert data(m)['direct'] and not data(m)['effect']
m.on_wait=m.script
go(m,5)
assert hs(m)==target
mark('first click after launch without journal')
m,up=camera(False)
assert click(m)==0
m.word(REQ,0)
m.files.clear()
assert click(m)==77 and not m.word(m.word(state+4)+0x1364)
mark('abandoned picker + removal of files')
for n in [0,1,2,3,4,31,32,65,815,4096,61401]:
    b=np.random.default_rng(n).bytes(n)
    if n:m.u.mem_write(tmp+3,b)
    assert m.call(0x11e197b0,tmp+3,n)==binascii.crc32(b)
mark('CRC32 unaligned')
regs=json.loads((HERE/'report/regions.json').read_text())['regions']
x=np.array([r['before-rec.jpg'] for r in regs.values()]+[[0,255,0],[14,48,54],[0,0,255],[255,255,0],[255,0,0],[185,128,90],[191,191,191]])/255.
pred=predict(x,q)*255
cube=samples(CARD/'IRVIBES.Z3D',x)[1]*255
assert np.max(np.abs(pred-cube))<10
for i in range(len(x)):
    if i in (0,1,8,9):assert pred[i,0]-max(pred[i,1:])>30
    else:assert np.max(np.abs(pred[i]-x[i]*255))<.01
mark('model only',dict(zip(list(regs)+['green','teal','blue','yellow','red','tan','grey'],np.round(pred,1).tolist())))
log['passed']=True
(HERE/'report/wz-regression.json').write_text(json.dumps(log,indent=2))
