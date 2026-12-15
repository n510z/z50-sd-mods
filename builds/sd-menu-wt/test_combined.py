"""WT on ARM. Start before files appear, then select IR, reject a broken profile, cancel and disable."""
from test_menu import *
from test_library import boot,tile
from test_live import LCD

def test_combined():
    from test_cold_entry import fresh,cold,SETUP,NKA
    from test_mods import apply,row
    early,mount=fresh(cold)
    original=early.files.copy()
    early.files.clear()
    def ready(cam,n):
        assert cam.waits[-1]==60
        cam.files.update(original)
    early.on_wait=ready
    assert list(mount(SETUP))==['SD ADD-ONS','APPS','GAMES','MY TOOLS','LIVE GUIDES']
    assert early.waits.count(60)==1
    assert list(struct.unpack('<4I',early.u.mem_read(NKA,16)))==cold[:4]
    for _ in range(4): assert 'APPS' in mount(SETUP)
    assert early.waits.count(60)==1
    files={'A:\\MONITOR.ON':b'WS LCD','A:\\HUE32.ON':b'WS ISP'}
    files.update({'A:\\'+p.name:p.read_bytes() for p in (HERE/'out/hue').glob('*.H32')})
    files.update({'A:\\'+p.name:p.read_bytes() for p in (HERE/'out/library').iterdir() if p.is_file()})
    m,_,_,_=boot(files,1)
    u=m.u
    y,uv,col,alpha=0xf1c5ac00,0xf1d88000,0xed127000,0xed1cfc00
    for a,n in [(y&~4095,0x60000),(uv&~4095,0x40000),(col,0x100000),(0x1062a000,4096)]:
        u.mem_map(a,n)
    u.mem_write(0x1062a000,raw[0x1062a000-BASE:0x1062b000-BASE])
    yy,cc=bytes([145])*(480*768),bytes([54,34])*(240*384)
    u.mem_write(y,yy)
    u.mem_write(uv,cc)
    for off,val in [(0x204,(480<<16)|720),(0x210,y),(0x220,uv)]:m.word(LCD+off,val)
    from test_mods import apply
    apply(m,'DISABLE 3D LUT')
    tile(m,True)
    assert m.menu('right','right','right','@combined-ir','ok')==0
    assert 'INFRARED VIBES' in m.shots['@combined-ir'][0]
    st=m.word(0xd0395ef4)
    def active():
        assert m.word(st+4116)==0 and m.word(st+4120)==0
        return bytes(u.mem_read(st+2680,13)).split(b'\0')[0],m.word(st+4132)
    assert active()==(b'IRVIBES.Z3D',1)
    m.word(0xc182c574,0)
    expected={}
    for base in [0xecca7000,0xecee7000,0xed127000]:
        if base!=col:u.mem_map(base,0x100000)
        expected[base]=bytes(u.mem_read(base,0x100000))
    data=tmp+1024
    ptr=tmp+512
    h=tmp+32
    m.word(h+4,0)
    u.mem_write(data,raw[0x1154f750-BASE:0x1154f750-BASE+1408])
    for i in range(22):m.word(ptr+4*i,data+i*64)
    m.call(symbols['sd_hue'],h,ptr)
    assert m.word(0x20381400)!=0x01000100
    assert active()==(b'IRVIBES.Z3D',1) and m.word(st+4136)==3
    for base,reference in expected.items():
        assert bytes(u.mem_read(base,0x100000))==reference
    m.files['A:\\NORDIC.H32']=files['A:\\ARCTIC.H32']
    tile(m,True)
    assert m.menu('right','ok','@wt-corrupt','menu')==0
    assert 'H32 ERROR' in m.shots['@wt-corrupt'][14]
    assert active()==(b'IRVIBES.Z3D',1)
    m.files['A:\\NORDIC.H32']=files['A:\\NORDIC.H32']
    tile(m,True)
    assert m.menu('right','@wt-nordic','menu')==0
    assert 'NORDIC PORTRAIT' in m.shots['@wt-nordic'][0]
    assert active()==(b'IRVIBES.Z3D',1)
    m.movie=0
    m.word(0xc24df5f4,0)
    assert m.parse()>1
    m.call(symbols['sd_hue'],h,ptr)
    assert m.word(0x20381400)==0x01000100
    m.movie=1
    m.word(0xc24df5f4,1)
    m.call(symbols['sd_hue'],h,ptr)
    assert m.word(0x20381400)!=0x01000100
    assert m.parse()>1
    for label in ['SUNSET','ARCTIC','NORDIC PORTRAIT','AMBER DUSK','SILVER MONO','SEA GLASS','INFRARED VIBES']:
        apply(m,label)
        assert active()[1] in [1,2]
        m.call(symbols['sd_hue'],h,ptr)
        assert m.word(st+4136)==3
    tile(m,True)
    assert m.menu('left','left','left','@wt-off','ok')==0
    assert 'DISABLE 3D LUT' in m.shots['@wt-off'][0]
    assert active()==(b'OFF',0)
    m.call(symbols['sd_hue'],h,ptr)
    assert m.word(0x20381400)==0x01000100
    assert u.mem_read(y,len(yy))==yy and u.mem_read(uv,len(cc))==cc
    result=dict(sha256=sha(raw),passed=True,method='WT ARM Unicorn. Simulated services, NV12, ISP upload. No camera recording.',
                late_mount=True,legacy_monitor_ignored=True,settings_shortcuts=True,source_unchanged=True,
                cancel_preserved=True,wrong_profile_preserved=True,photo_movie_gate=True,profiles=7,off=True)
    print(result)
    (HERE/'report/combined.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':test_combined()
