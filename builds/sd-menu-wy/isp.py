from test_menu import *
def fixture(m):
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
    return upload,hs,h
