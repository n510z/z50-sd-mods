"""Exercise real C2.60 imp_config including native matrix, RGB, HS and gain writers."""
from test_menu import *
from test_library import boot,tile
from test_mods import apply,row
from direct4 import decode,encode,C,AX
import binascii

def run(measure=False):
    files={'A:\\DIRECT4.ON':b'WU','A:\\HUE32.ON':b'WS ISP'}
    files.update({'A:\\'+p.name:p.read_bytes() for p in (HERE/'out/direct').glob('*.D4P')})
    files.update({'A:\\'+p.name:p.read_bytes() for p in (HERE/'out/library').iterdir() if p.is_file()})
    m,_,_,_=boot(files,1)
    u=m.u
    for a in [0x1063f000,0x10111000,0x1062a000,0x10206000]:
        if not any(lo<=a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(a,4096)
        u.mem_write(a,raw[a-BASE:a-BASE+4096])
    p=tmp+256
    g=tmp+512
    r,h,y=tmp+768,tmp+832,tmp+960
    mat=np.array([[109,366,37],[-59,-197,256],[256,-233,-23]],dtype='i4')
    u.mem_write(g,struct.pack('<10h',*mat.ravel(),235))
    ramp=np.minimum(4095,np.arange(65)*64)
    rgb=np.stack([np.r_[np.maximum(0,ramp-i*5),0] for i in range(6)]).astype('<u2')
    hs=np.frombuffer(raw,'<u2',22*32,0x1154f750-BASE).copy().reshape(22,32)
    hs[12:]=np.arange(10)[:,None]+50
    gain=np.stack([np.r_[np.arange(257)*(i+1)+3000+i*250,117] for i in range(4)]).astype('<u2')
    gain[3,100]=16381
    def tables(ptr,a,data):
        for i,v in enumerate(data):
            m.word(ptr+i*4,a)
            u.mem_write(a,v.tobytes())
            a+=v.nbytes
    tables(r,tmp+1024,rgb)
    tables(h,tmp+2048,hs)
    tables(y,tmp+4096,gain)
    def upload(inst=0,full=True,movie=1,reset=True):
        handle=tmp+32+inst*32
        m.word(handle+4,inst)
        m.word(0xc24df5f4,movie)
        for ix,addr in [(21,g),(25,r),(26,h),(30,y)]:m.word(p+4*ix,addr if full else 0)
        original=bytes(u.mem_read(p,6300))
        base=0x20380000+inst*0x40000
        if reset:u.mem_write(base,b'\xee'*24576)
        assert m.call(0x100e19f2,handle,p,0,0)==0
        assert original==u.mem_read(p,6300)
        def rd(off,n):return np.frombuffer(bytes(u.mem_read(base+off,n*2)),'<u2').astype('i4')
        a=rd(0xb00,10)
        assert a[1]==235 or not full
        return [a[[0,3,2,5,4,7,6,9,8]].reshape(3,3),
          np.stack([rd(off,66) for off in [0x49f0,0x4a74,0x4afc,0x4b80,0x4c08,0x4c8c]]),
          rd(0x1400,704).reshape(22,32),
          np.stack([rd(off,258) for off in [0x5134,0x533c,0x5544,0x574c]])]
    def check(got,expected):
        for i,(a,b) in enumerate(zip(got,expected)):
            if not np.array_equal(a,b):
                e=np.argwhere(a!=b)[0]
                raise AssertionError((i,e,a[tuple(e)],b[tuple(e)]))
    stock=[mat&8191,rgb,hs,gain]
    def calc(blob):
        M,V,H,G=decode(blob)
        cm=np.floor(M@mat+.5).astype(int)&8191
        out=rgb.copy()
        for i in range(6):
            out[i,:65]=np.minimum(4095,np.floor(.5+4096*np.interp(rgb[i,:65]/4096,C,V[i//2])))
        hue=hs.copy()
        for i in range(12):hue[i]=H[i//2]&4095
        gg=gain.copy()
        f=np.floor(.5+1024*np.interp(np.arange(257)/256,AX,G))
        gg[2:,:257]=np.minimum(16383,np.floor((gg[2:,:257]*f+512)/1024))
        return [cm,out,hue,gg]
    if measure: return cost(m,upload)
    check(upload(),stock)
    apply(m,'DISABLE 3D LUT')
    tile(m,True)
    assert m.menu('right','right','right','@ir','ok')==0
    assert 'INFRARED VIBES' in m.shots['@ir'][0] and 'ISP4' in m.shots['@ir'][14]
    blob=files['A:\\IRVIBES.D4P']
    ir=calc(blob)
    for i in (0,1):
        check(upload(i),ir)
        check(upload(i),ir)
        assert all(np.any(a!=b) for a,b in zip(ir,stock))
    # Corrupted payload, excessive length, wrong cube and invalid coefficients with valid CRC.
    bad=bytearray(blob)
    struct.pack_into('<h',bad,8,3100)
    struct.pack_into('<I',bad,812,binascii.crc32(bad[:812]))
    for invalid in [blob[:-1],blob+b'x',blob[:20]+b'xyz'+blob[23:],files['A:\\ARCTIC.D4P'],bytes(bad)]:
        m.files['A:\\IRVIBES.D4P']=invalid
        assert m.choose(row(m,'INFRARED VIBES'))==2**32-67
        check(upload(),ir)
    m.files['A:\\IRVIBES.D4P']=blob
    apply(m,'ARCTIC')
    ar=calc(files['A:\\ARCTIC.D4P'])
    check(upload(0,False,reset=False),ar)
    check(upload(1,False,reset=False),ar)
    check(upload(),ar)
    check(upload(movie=0),stock)
    check(upload(),ar)
    apply(m,'DISABLE 3D LUT')
    check(upload(full=False,reset=False),stock)
    check(upload(),stock)
    # Identity round-trip, including a nonzero padding word.
    ident=np.tile(np.array([256,0,0,256,0,0])[:,None],(1,32))
    m.files['A:\\IRVIBES.D4P']=encode(blob[4:8],(np.eye(3),np.tile(C,(3,1)),ident,np.ones(5)))
    apply(m,'INFRARED VIBES')
    check(upload(),stock)
    m.files['A:\\IRVIBES.D4P']=blob
    results={}
    for name,label in [('IRVIBES','INFRARED VIBES'),('ARCTIC','ARCTIC'),('NORDIC','NORDIC PORTRAIT'),
                       ('EMBER','AMBER DUSK'),('SUNSET','SUNSET'),('SILVER','SILVER MONO'),('LUT01','SEA GLASS')]:
        apply(m,label)
        exp=calc(files['A:\\'+name+'.D4P'])
        for i in [0,1]:check(upload(i),exp)
        results[name]=[int(np.sum(a!=b)) for a,b in zip(exp,stock)]
    apply(m,'INFRARED VIBES')
    m.word(h+3*4,0)
    partial=upload()
    assert (partial[2][3]==0xeeee).all()
    check(partial[2][[1,5,7,9,11]],hs[[1,5,7,9,11]])
    check(partial[2][0::2],ir[2][0::2])
    # WW: the camera P[0x15] is an RGB CMAT (rows ~1024). Apply TI*m*T, as in matrix4.
    T12=np.array([871,2929,296,-469,-1579,2048,2048,-1860,-188]).reshape(3,3)
    TI12=np.array([4096,0,6450,4096,-767,-1917,4096,7601,0]).reshape(3,3)
    def cmat_rgb(blob,A):
        mq=np.array(struct.unpack_from('<9h',blob,8)).reshape(3,3)
        k=(TI12@((mq@T12+512)>>10)+8192)>>14
        return ((k@A+512)>>10)&8191
    cam=np.array([[990,29,6],[4,1023,-3],[0,17,1007]])
    rgb_cases={}
    for name,A in [('identity',np.eye(3,dtype=int)*1024),('camera-2026-12-15',cam)]:
        u.mem_write(g,struct.pack('<9h',*A.ravel()))
        got=upload()[0]
        exp=cmat_rgb(blob,A)
        check(got,exp)
        signed=((got.astype(int)^4096)&8191)-4096
        assert not np.array_equal(signed,A)
        assert np.all(np.abs(signed.sum(1)-A.sum(1))<=3), signed.sum(1)  # neutral greys kept
        rgb_cases[name]=signed.tolist()
    u.mem_write(g,struct.pack('<9h',*mat.ravel()))
    # WW: movie LV passes only bank 1 (identity ramp); mirror the curve into bank 0.
    ident=np.r_[ramp,0].astype('<u2')
    for i in range(6):
        m.word(r+4*i,(tmp+1024+132*i) if i&1 else 0)
        if i&1: u.mem_write(tmp+1024+132*i,ident.tobytes())
    ir_v=decode(blob)[1]
    curve=[np.minimum(4095,np.floor(.5+4096*np.interp(ramp/4096,C,ir_v[c]))) for c in range(3)]
    def banks():
        return upload(reset=True)[1] if not banks.keep else upload(reset=False)[1]
    banks.keep=False
    got=banks()
    for c in range(3):
        check([got[2*c,:65],got[2*c+1,:65]],[curve[c],curve[c]])
    apply(m,'DISABLE 3D LUT')
    banks.keep=True
    got=banks()
    for c in range(3):
        check([got[2*c,:65],got[2*c+1,:65]],[ramp,ramp])
    banks.keep=False
    got=banks()
    assert (got[0::2]==0xeeee).all()  # never mirrored with the LUT off: bank 0 untouched
    # ISP4 switched off while bank 0 holds the curve: one restoring pass, then stock.
    apply(m,'INFRARED VIBES')
    got=banks()
    check([got[0,:65]],[curve[0]])
    st=m.word(0xd0395ef4)
    m.word(st+0x1338,0)
    m.word(p+4*25,0)  # sparse LV refresh: no RGB tables
    m.word(p+4*21,0); m.word(p+4*26,0); m.word(p+4*30,0)
    handle=tmp+32
    m.word(0xc24df5f4,1)
    base0=0x20380000
    u.mem_write(base0,b'\xee'*24576)
    assert m.call(0x100e19f2,handle,p,0,0)==0
    b0=np.frombuffer(bytes(u.mem_read(base0+0x49f0,130)),'<u2').astype('i4')
    check([b0],[ramp])
    u.mem_write(base0,b'\xee'*24576)
    assert m.call(0x100e19f2,handle,p,0,0)==0
    assert (np.frombuffer(bytes(u.mem_read(base0+0x49f0,130)),'<u2')==0xeeee).all()
    m.word(st+0x1338,1)
    apply(m,'DISABLE 3D LUT')
    for i in range(6):
        m.word(r+4*i,tmp+1024+132*i)
    tables(r,tmp+1024,rgb)
    # WW: the picker holds the ISP profile off and restores it on MENU.
    apply(m,'INFRARED VIBES')
    st=m.word(0xd0395ef4)
    slot,epoch=m.word(st+0x1024),m.word(st+0x133c)
    assert slot>=3
    tile(m,True)
    assert m.menu('menu')==0
    assert m.word(st+0x1024)==slot and m.word(st+0x133c)==epoch+2
    tile(m,True)
    assert m.menu('right','ok')==0
    assert m.word(st+0x1024)>=3 and m.word(st+0x133c)>=epoch+4
    picker_hold=dict(cancel_restores=True,commit_applies=True)
    result=dict(passed=True,sha256=sha(raw),profiles=results,order=['CMAT','RGB65','HS','Y2C'],
        rgb_cmat=rgb_cases,bank0_mirror=True,picker_hold=picker_hold,
        method='ARM Unicorn C2.60 imp_config init=0, simulated MMIO and SD, synthetic P and Nikon identity sector table',
        instances=[0,1],identity=True,partial=True,replay=True,photo_bypass=True,invalid_rejected=5,
        d4p={k[3:]:sha(v) for k,v in files.items() if k.endswith('.D4P')})
    print(result)
    (HERE/'report/direct-arm.json').write_text(json.dumps(result,indent=2))
def cost(m,upload):
    from unicorn import UC_HOOK_BLOCK
    import capstone
    cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
    cache={}
    counters=[0,0]
    def count(u,pc,size,_):
        if pc<0x11e1942c or pc>=BASE+len(raw):return
        k=pc,size
        if k not in cache:cache[k]=len(list(cs.disasm(raw[pc-BASE:pc-BASE+size],pc)))
        counters[0]+=cache[k]
        counters[1]+=1
    hook=m.u.hook_add(UC_HOOK_BLOCK,count)
    out={}
    for label in ['DISABLE 3D LUT','INFRARED VIBES','ARCTIC']:
        apply(m,label)
        observations=[]
        for full in [True,False,True]:
            counters[:]=[0,0]
            upload(full=full,reset=False)
            observations.append(counters[0])
        out[label]=observations
    m.u.hook_del(hook)
    assert out['INFRARED VIBES'][1]<out['INFRARED VIBES'][0]
    report=dict(sha256=sha(raw),passed=True,order=['full','empty','full'],instructions=out,
        method='Estimated Thumb instructions in executed extension blocks in Unicorn, including conditional instructions. Excludes native code and memcpy. No cycle or CPU load measurement.')
    print(report)
    (HERE/'report/direct-cost.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':run('--cost' in sys.argv)
