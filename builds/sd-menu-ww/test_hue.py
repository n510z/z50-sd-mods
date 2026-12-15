"""WU ARM image, original C2.60 upload loop and writers, simulated MMIO. No camera access."""
from test_menu import *
from test_mods import apply, row
from test_library import boot, tile
from fit_sectors import predict
from pathlib import Path

def test_hue():
    profile=(HERE/'out/hue/IRVIBES.H32').read_bytes()
    files={'A:\\IRVIBES.H32':profile,'A:\\HUE32.ON':b'1'}
    m,_,_,_=boot(files,1)
    u=m.u
    for lo,hi in [(0x100e1000,0x100e2000),(0x10112000,0x10114000),(0x1062a000,0x1062c000)]:
        for addr in range(lo,hi,4096):
            if not any(a<=addr<=b for a,b,_ in u.mem_regions()):u.mem_map(addr,4096)
            u.mem_write(addr,raw[addr-BASE:addr-BASE+4096])
    stock=np.frombuffer(raw,'<u2',count=22*32,offset=0x1154f750-BASE).reshape(22,32).copy()
    assert np.all(stock[[0,1,6,7]]==256)
    # Non-identity witness for untouched slots.
    for i in range(12,22):stock[i]=i
    h=tmp+32
    params=tmp+160
    pointers=tmp+512
    data=tmp+768
    m.word(params+0x68,pointers)
    u.mem_write(data,stock.tobytes())
    def upload(inst=0,skip=()):
        base=0x20381400+inst*0x40000
        u.mem_write(base,b'\xee'*1408)
        m.word(h+4,inst)
        for i in range(22):m.word(pointers+4*i,0 if i in skip else data+64*i)
        u.reg_write(UC_ARM_REG_R4,h)
        u.reg_write(UC_ARM_REG_R5,params)
        m.call(0x100e1cd8,end=0x100e1cfa)
        assert u.reg_read(UC_ARM_REG_R6)==22
        assert bytes(u.mem_read(data,1408))==stock.tobytes()
        return np.frombuffer(bytes(u.mem_read(base,1408)),'<u2').reshape(22,32).copy()
    assert np.array_equal(upload(),stock)
    assert m.menu('menu')==0
    apply(m,'INFRARED VIBES')
    rows=np.frombuffer(profile,'<i2',count=192,offset=8).reshape(6,32)
    wanted=stock.copy()
    for i in range(12):wanted[i]=rows[i//2]&4095
    for inst in (0,1):
        got=upload(inst)
        assert np.array_equal(got,wanted),(inst,got[:12,0],wanted[:12,0])
    bank=upload(1,(3,))
    assert (bank[3]==0xeeee).all()
    assert np.array_equal(bank[1],stock[1]) and np.array_equal(bank[0],wanted[0])
    m.word(0xc24df5f4,0)
    assert np.array_equal(upload(),stock)
    m.word(0xc24df5f4,1)
    apply(m,'DISABLE 3D LUT')
    assert np.array_equal(upload(),stock)
    # Confirm the same choice from i, with wrap-around from the OFF row.
    tile(m,True)
    assert m.menu('right','right','right','@ir-hue-ok','ok')==0
    assert 'INFRARED VIBES' in m.shots['@ir-hue-ok'][0]
    assert np.array_equal(upload(),wanted)
    m.files['A:\\IRVIBES.H32']=profile[:-1]+bytes([profile[-1]^1])
    assert m.choose(row(m,'INFRARED VIBES'))==2**32-67
    assert np.array_equal(upload(),wanted)
    m.files['A:\\IRVIBES.H32']=(HERE/'out/hue/ARCTIC.H32').read_bytes()
    assert m.choose(row(m,'INFRARED VIBES'))==2**32-67
    assert np.array_equal(upload(),wanted)
    apply(m,'DISABLE 3D LUT')
    assert np.array_equal(upload(),stock)
    packed=(wanted[:12:2].astype('i4')+2048)%4096-2048
    green=np.rint(255*predict(np.array([[0.,1.,0.]]),packed))[0].astype(int).tolist()
    assert green[0]>220 and green[1]<50
    result=dict(sha256=sha(raw),model='WU ARM wrapper and Nikon upload function in Unicorn with modelled memory and services, BT.709 estimate. No physical video.',instances=[0,1],rows_per_bank=6,stock_restored=True,wrong_profile_rejected=True,other_slots_unchanged=True,missing_bank_skipped=True,model_green=green,passed=True)
    print(result,flush=True)
    (HERE/'report/hue-arm.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':test_hue()
