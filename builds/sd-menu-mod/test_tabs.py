"""Unicorn. Execute the root dispatch, SD tabs, config parser and ARM guide renderer."""
from test_mods import *
from test_live import setup,Y,UV
from test_apps_s140 import ALPHA
def test_tabs():
    old=Lab.service
    tasks=[]
    def service(self,u,addr,size,name):
        if name in ('cre','sta'):
            if name=='cre':
                ptr=u.reg_read(UC_ARM_REG_R0)
                tasks.append(self.word(ptr+8))
            u.reg_write(UC_ARM_REG_R0,25 if name=='cre' else 0)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
        else:return old(self,u,addr,size,name)
    Lab.service=service
    try:m,yy,cc=setup()
    finally:Lab.service=old
    out=dict(sha256=sha(raw),model='Unicorn. Mock RTOS, LCD, menu object, SD, keys. ARM code for all rendering.')
    u=m.u
    for x in [0x10384000,0xc1837000,0xc182c000]:
        if not any(l<=x<=h for l,h,_ in u.mem_regions()):u.mem_map(x,4096)
    u.mem_write(0x1038449a,raw[0x1038449a-BASE:0x103844a4-BASE])
    m.word(0xc183770c,0x10002)
    m.word(0xc182c574,0)
    def stub(u,addr,size,name):
        u.reg_write(UC_ARM_REG_R0,0xc183770c if addr==0x1041e094 else 0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for a in [0x1041e094,0x11e179ec]:u.hook_add(UC_HOOK_CODE,stub,None,begin=a,end=a)
    # Only the last native icon can scroll into SD via DOWN.
    original=m.camera_picture
    bg=bytearray(original[0])
    bg[388*1440+8:388*1440+12]=bytes([200,200,30,150])
    m.camera_picture=bytes(bg),original[1]
    u.mem_write(COLOR,bytes(bg))
    m.call(0x1038449a,0x248)
    assert m.word(0xd0395eec)==0x54414254
    assert m.menu('@sd-bottom','ok','@sd-list','menu')==0
    m.camera_picture=original
    u.mem_write(COLOR,original[0])
    m.call(0x1038449a,0x249)
    assert m.word(0xd0395eec)==0x54414253
    steps=['@tabs','up','@guides','right','@guide-focus']+['down']*4
    for i in range(2):
        steps+=['ok','ok','@gold-menu','down','ok','@thirds','down','ok','@frame','down','down','down','ok','@off','down','left','right']+['down']*4
    assert m.menu(*steps,'ok','@gold-menu','menu')==0
    assert m.shots['@gold-menu']!=m.shots['@thirds']
    out['switches']=11
    out['menu_returns']=2
    assert len(tasks)==1
    s=m.word(0xd0395ef4)
    p=bytes(u.mem_read(s,4108)).find(b'GOLD.GDE\0')
    assert p>0
    grid=s+p-268
    assert m.word(grid)==4
    assert m.word(grid-8)==9
    u.mem_write(ALPHA,bytes(720*480))
    u.mem_write(ALPHA+274+720*100,b'\xff\xff')
    before=m.osd()
    def frame(show):return m.call(symbols['sd_grid_tick'],grid,show)
    assert frame(1)==404
    m.word(grid+8,404)
    pix,a=m.osd()
    assert pix[100*1440+548:100*1440+552]==before[0][100*1440+548:100*1440+552]
    assert a[274+720*100]==255
    alpha=np.frombuffer(a,np.uint8).reshape(480,720)
    assert np.all(alpha[192]==193) and np.all(alpha[287]==193)
    assert np.all(alpha[101,274:276]==193) and np.all(alpha[101,444:446]==193)
    out['grid_pixels']=int(np.count_nonzero(alpha==193))
    assert frame(0)==0 and m.osd()[1]==before[1]
    assert u.mem_read(Y,yy.size)==yy.tobytes() and u.mem_read(UV,cc.size)==cc.tobytes()
    # The UI session reuses the SD text buffers. Refresh action pointers.
    assert m.parse()>1
    masks=[]
    for i,corner in enumerate(('LOWER RIGHT','LOWER LEFT','UPPER RIGHT','UPPER LEFT')):
        m.word(grid-4,0)  # mock the end of the previous RTOS task
        apply(m,'SPIRAL '+corner)
        u.mem_write(ALPHA,bytes(720*480))
        assert frame(1)==404
        m.word(grid+8,404)
        mask=np.frombuffer(m.osd()[1],np.uint8).reshape(480,720)==193
        masks.append(mask)
        assert mask.sum()>1000 and not mask[:38].any() and not mask[442:].any()
        assert frame(0)==0 and not any(m.osd()[1])
    out['spiral_pixels']=[int(a.sum()) for a in masks]
    for flip,a in zip((np.fliplr,np.flipud,lambda x:x[::-1,::-1]),masks[1:]):
        assert np.array_equal(a,flip(masks[0])),(out,int((a!=flip(masks[0])).sum()))
    out['mirror_exact']=True
    assert u.mem_read(Y,yy.size)==yy.tobytes() and u.mem_read(UV,cc.size)==cc.tobytes()
    m.word(grid-4,0)
    m.files['A:\\GOLD.GDE']=b'Z50GRID 1|FFFFFF\n0,0,1001,0'
    assert m.choose(row(m,'GOLDEN GRID'))==2**32-61 and m.word(grid-8)==9
    apply(m,'LIVE GUIDES')
    assert m.word(grid-8)==0
    out.update(passed=True,unchanged_live_planes=True,retained_osd=True,bad_grid_rejected=True)
    (HERE/'report/tabs.json').write_text(json.dumps(out,indent=2))
    print(out)
if __name__=='__main__':test_tabs()

