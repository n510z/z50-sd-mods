from lab import *
from test_apps_s140 import ALPHA
from PIL import Image
def draw():
 m,_=prepare(False)
 m.word(0xc182c574,0)
 u=m.u
 u.mem_write(ALPHA,bytes(720*480))
 u.mem_write(COLOR,bytes(720*480*2))
 def paint(fps):return m.call(symbols['badge'],fps)
 for rate in (25,30):
    assert paint(rate)>0 and paint(rate)==0
    pix=np.frombuffer(m.osd()[0],np.uint8).reshape(480,360,4).astype(float)
    y=pix[:,:,:2].reshape(480,720)-16
    cb,cr=[pix[:,:,i].repeat(2,1)-128 for i in (2,3)]
    rgb=np.stack([1.164*y+1.596*cr,1.164*y-.392*cb-.813*cr,1.164*y+2.017*cb],axis=-1)
    alpha=np.frombuffer(m.osd()[1],np.uint8).reshape(480,720,1)/255
    rgb=rgb*alpha+np.array([77,87,96])*(1-alpha)
    Image.fromarray(rgb.clip(0,255).astype('uint8')[46:84,:180]).resize((540,114),Image.Resampling.NEAREST).save(HERE/'report'/f'badge-{rate}.png')
    p=ALPHA+60*720+32
    u.mem_write(p,b'\0\0')
    assert paint(rate)==1
    u.mem_write(p,b'\xff\xff')
    assert paint(rate)==0 and bytes(u.mem_read(p,2))==b'\xff\xff'
    u.mem_write(p,b'\0\0')
    assert paint(0)>0 and not any(m.osd()[1])
def hs(m):return bytes(m.u.mem_read(0x20381400,768))
def select(m,*keys):
 assert click(m)==0
 m.word(0xd0395ee4,0)
 assert m.menu(*keys)==0
 assert not m.position and not m.word(m.word(state+4)+0x1364)
def profile(photo,pc):
 m,_=prepare(photo,pc)
 up,_,_=fixture(m)
 up(movie=m.movie)
 stock=hs(m)
 m.word(0xc180afc8,tmp+32)
 m.on_wait=None
 assert launch(m)
 d=data(m)
 assert d['name']=='IRVIBES.Z3D' and d['effect']==24
 ir=hs(m)
 assert ir!=stock
 up(movie=m.movie,reset=False)
 assert hs(m)==ir
 m.on_wait=m.script
 select(m,'right','menu')
 assert hs(m)==ir and data(m)['name']==d['name']
 select(m,'right','ok')
 assert hs(m)!=ir and data(m)['name']=='NORDIC.Z3D'
 select(m,'left','ok')
 assert hs(m)==ir
 select(m,*(['left']*5+['ok']))
 assert hs(m)==stock and not data(m)['effect']
 return dict(photo=photo,pc=pc,saved=d,ir_changed=sum(a!=b for a,b in zip(ir,stock)))
def run():
 draw()
 m,_=prepare(True)
 for mode in (2,3,255,0xffffffff):
    m.word(0xc24df5f4,mode)
    m.call(0x11e1e7d5,0x11223344) # must exit without dereferencing this pointer
 log=[]
 for photo in (True,False):
    for pc in (0,1,2):
        log.append(profile(photo,pc))
        print(log[-1],flush=True)
 (HERE/'report/lut.json').write_text(json.dumps(dict(sha256=sha(raw),passed=True,invalid_modes=4,tests=log),indent=2))
if __name__=='__main__':run()
