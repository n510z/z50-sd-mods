"""C2.60 ARM tests using the project's Unicorn camera service fixtures."""
from test_menu import *
from test_apps_s140 import TOUCH
from test_cube import lab
from PIL import Image
from build import SOURCE
import binascii

def labels(m):
    def string(ptr): return bytes(m.u.mem_read(ptr,26)).split(b'\0')[0].decode()
    return [string(m.word(m.p+16+20*i)) for i in range(m.word(m.p+4))]
def row(m,title):
    for i in range(m.word(m.p)):
        p=m.word(m.p+256+20*i)
        if p and bytes(m.u.mem_read(p,26)).split(b'\0')[0].decode()==title:return i
    raise KeyError(title)
def apply(m,title):
    rc=m.choose(row(m,title))
    assert rc==0,(title,hex(rc))
def scene(m,file):
    pix=np.frombuffer(m.osd()[0],np.uint8).reshape(480,360,4).astype(float)
    y=pix[:,:,:2].reshape(480,720)-16
    cb,cr=[pix[:,:,i].repeat(2,1)-128 for i in (2,3)]
    rgb=np.stack([1.164*y+1.596*cr,1.164*y-.392*cb-.813*cr,1.164*y+2.017*cb],axis=-1)
    Image.fromarray(rgb.clip(0,255).astype('uint8')).save(HERE/'report'/file)

def nes(movie):
    m=lab()
    m.movie=movie
    assert m.parse()>1
    frames=[]
    def tick(m,n):
        if n in (12,35):
            frames.append(sha(m.osd()[0]))
            scene(m,'dendy-%d-%d.png'%(movie,n))
        if n==13: m.keys('right')
        if n==30: m.keys()
        if n>=45: m.word(TOUCH,1)
    m.on_wait=tick
    rc=m.choose(row(m,'SCROLL TEST'))
    print('DENDY',movie,rc,len(m.waits),frames,flush=True)
    assert 2<rc<100 and len(set(frames))==2 and m.osd()==m.camera_picture and not m.position
    return rc

def test_mods():
    result=dict(sha256=sha(raw),fixture='Unicorn C2.60, mocked SD, RTOS, key, screen and audio services')
    assert not binascii.crc_hqx(raw,0)
    m=lab()
    assert m.parse()==7
    assert labels(m)==['SETTINGS','VIDEO PROFILES','SD PICTURE CONTROL','APPS','GAMES','THEMES','LIVE GUIDES']
    result['tabs']=labels(m)
    p='A:\\MOD08.Z50'
    m.files[p]=b'Z50MOD 1|V|CUSTOM\nrate|155/119|MY RATE\n'
    assert m.parse()==8
    apply(m,'MY RATE')
    assert m.rates()[-2:]==(155000000,119000000)
    apply(m,'CUSTOM')
    assert m.parse()==7 and m.rates()[-2:]!=(155000000,119000000)
    assert 'CUSTOM' not in labels(m)
    apply(m,'CUSTOM')
    assert m.parse()==8
    m.files[p]=b'Z50MOD 1|V|BAD\nrate|300/100|OUT OF RANGE\n'
    assert m.parse()==7
    m.files[p]=b'Z50MOD 1|B|BAD\napp|..\\A.NKA|PATH\n'
    assert m.parse()==7
    m.files[p]=b'x'*1025
    assert m.parse()==7
    del m.files[p]
    assert m.parse()==7
    apply(m,'OG 25P - 144 / 120')
    assert m.sets[-1]==(2,5,0) and m.rates()[-2:]==(144000000,120000000)
    apply(m,'VIDEO PROFILES')
    assert not m.word(0xd0395ec0)
    assert m.parse()==6
    apply(m,'VIDEO PROFILES')
    assert m.parse()==7
    apply(m,'ARCTIC')
    s=m.word(0xd0395ef4)
    assert m.word(s+2676)
    apply(m,'SD PICTURE CONTROL')
    assert not m.word(s+2676)
    assert m.parse()==6
    apply(m,'SD PICTURE CONTROL')
    assert m.parse()==7
    apply(m,'GAMES')
    fresh=Lab()
    fresh.files.update(m.written)
    assert fresh.parse()==6 and 'GAMES' not in labels(fresh)
    apply(fresh,'ALL ADD-ONS')
    assert fresh.parse()==1
    apply(fresh,'ALL ADD-ONS')
    assert fresh.parse()==6 and 'GAMES' not in labels(fresh)
    assert fresh.menu('@controls','left','left','down','ok','@lagoon','menu')==0
    assert 'LAGOON' in fresh.shots['@lagoon'][4]
    m=lab()
    m.movie=0
    assert m.parse()==7
    assert labels(m)==['SETTINGS','SD PICTURE CONTROL','APPS','GAMES','THEMES','PHOTO TOOLS','LIVE GUIDES']
    result['photo']=labels(m)
    assert m.menu('@photo','right','right','ok','@level','menu')==0
    assert 'RGB LEVELS' in m.shots['@level'][13]
    assert m.menu('right','right','right','@games','menu')==0
    assert 'SCROLL TEST' in m.shots['@games'][4]
    # A name-only placeholder tests presence detection, never loads this file as a game.
    m.files['A:\\MARIO.NES']=b'fixture'
    assert m.parse()==8 and 'MARIO' in labels(m)
    del m.files['A:\\MARIO.NES']
    assert m.parse()==7
    result['toggles']=result['reload']=result['rate_and_mode']=result['invalid_skipped']=True
    result['dendy_frames']=[nes(0),nes(1)]
    (HERE/'report/modules.json').write_text(json.dumps(result,indent=2))
    print('PASS',result)
if __name__=='__main__':test_mods()
