"""Live view and changes on hover on actual Thumb code with controlled Y/UV DMA frames."""
from test_cube import lab, render
from test_menu import HERE, raw, sha, symbols
from reference import sample
import numpy as np
import json
from pathlib import Path

LCD=0x20144000
Y=0xef194000
UV=0xef2c1400
def setup():
    m=lab()
    for p in (Y,UV):
        m.u.mem_map(p&~4095,0x50000)
    for offset,value in [(0x110,1),(0x200,0x300004),(0x204,(404<<16)|720),
                         (0x240,768),(0x250,768),(0x260,0),(0x210,Y),(0x220,UV)]:
        m.word(LCD+offset,value)
    yy=np.tile(np.linspace(16,235,768,dtype=np.uint8),(404,1))
    c=np.empty((202,768),np.uint8)
    c[:,::2]=np.linspace(65,186,202,dtype=np.uint8)[:,None]
    c[:,1::2]=np.linspace(65,186,384,dtype=np.uint8)
    m.u.mem_write(Y,yy.tobytes())
    m.u.mem_write(UV,c.tobytes())
    return m,yy,c

def enter(m,*keys):
    m.word(0xd0395eec,0x3145564c)
    m.events=list(keys)
    rc=m.call(symbols['sd_menu'])
    assert m.osd()==m.camera_picture and not m.position
    assert sum(1 if x=='sus' else -1 for x,_,_ in m.svc)==0
    return rc

def test_live():
    m,yy,c=setup()
    def tick(m,n):
        m.script(m,n)
        if n==1:
            yy[:,80:140]=235
            m.u.mem_write(Y,yy.tobytes())
    m.on_wait=tick
    def torn(cam,n):
        if cam.waits[-1]==10:
            cam.u.mem_write(UV,c.tobytes())
        else: cam.script(cam,n)
    m.u.mem_write(UV+100*768,bytes(768))
    m.on_wait=torn
    assert enter(m,'@lv-recovered','menu')==0 and 10 in m.waits
    m.waits.clear()
    m.on_wait=tick
    assert enter(m,'@lv-sunset','@lv-motion','right','@lv-arctic','up','@lv-before','ok')==0
    assert m.u.mem_read(Y,yy.size)==yy.tobytes() and m.u.mem_read(UV,c.size)==c.tobytes()
    for key,expected in [('sunset','SUNSET'),('motion','SUNSET'),('arctic','ARCTIC'),('before','ORIGINAL')]:
        assert expected in m.shots['@lv-'+key][0]
    from PIL import Image
    def image(name):
        return np.array(Image.open(HERE/'report'/('lv-'+name+'.png')))[38:442]
    a,b,d,e=map(image,('sunset','motion','arctic','before'))
    assert np.array_equal(a[:,160:],b[:,160:]) and not np.array_equal(a,b)
    assert not np.array_equal(b,d) and not np.array_equal(d,e)
    p=sample(8,8,1)
    ref=lab()
    assert ref.choose(19)==0
    expect=render(ref,p)
    assert np.array_equal(render(m,p),expect)
    m.on_wait=m.script
    assert enter(m,'','left','@lv-back','menu')==0
    assert 'SUNSET' in m.shots['@lv-back'][0]
    assert np.array_equal(render(m,p),expect)
    m.files['A:\\SUNSET.Z3D']=b'broken'
    assert enter(m,'','left','@lv-bad','ok','menu')==0
    assert 'READ ERROR' in m.shots['@lv-bad'][0]
    assert np.array_equal(render(m,p),expect)
    m.word(LCD+0x210,0xefffffff)
    assert enter(m)==2**32-56
    m.word(LCD+0x210,Y)
    m.word(0xd0395eec,0x31434950)
    assert m.menu('@lv-shortcut','menu')==0
    assert 'ARCTIC' in m.shots['@lv-shortcut'][0]
    assert enter(m,'','right','@lv-off','ok')==0
    assert 'DISABLE 3D LUT' in m.shots['@lv-off'][0]
    s=m.word(0xd0395ef4)
    assert s and not m.word(s+2676)
    assert m.u.mem_read(s+2680,4)==b'OFF\0'
    assert enter(m,'','right','@lv-flat10','down','@lv-dev10','ok')==0
    assert m.word(s+8) in (5,6) and m.word(s+12)==1 and not m.word(s+2676)
    assert enter(m,'@lv-again','right','@lv-dev12','down','@lv-flat12','ok')==0
    assert m.word(s+8) in (5,6) and m.word(s+12)==0 and not m.word(s+2676)
    for name in ('10','12'):
        assert not np.array_equal(image('flat'+name),image('dev'+name))
    assert np.array_equal(image('again'),image('dev10'))
    assert enter(m,'','right','@lv-cancel-ir','menu')==0
    assert m.word(s+8) in (5,6) and not m.word(s+2676)
    assert enter(m,'','right','@lv-infrared','ok')==0
    assert not (m.word(s+8)&4) and m.word(s+2676)
    assert m.u.mem_read(Y,yy.size)==yy.tobytes() and m.u.mem_read(UV,c.size)==c.tobytes()
    evidence=dict(log10=True,log12=True,display_toggle=True,log_to_lut=True,torn_row_retried=True,off_cleared=True,sha256=sha(raw),model='Unicorn, C2.60 EG with OS, card and LCD fixtures',
                  height=404,stride=768,width=720,frames_changed=int(np.any(a!=b,axis=-1).sum()),
                  changed_by_scroll=int(np.any(b!=d,axis=-1).sum()),applied='ARCTIC',cancel_preserved=True,
                  invalid_file_preserved=True,osd_restored=True,passed=True)
    (HERE/'report/live-tests.json').write_text(json.dumps(evidence,indent=2))
    print(evidence)
if __name__=='__main__': test_live()
