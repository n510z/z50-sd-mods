import build_xa as xa
from read_xa import TAG,read_lut
import sys
sys.path.insert(0,str(xa.WY))
from replay import *
from isp import fixture
fw=xa.FW.read_bytes()
fn=struct.unpack_from('<I',fw,xa.SLOT-BASE)[0]
m,_=make(1)
for f in (xa.HERE/'ir2').iterdir():
    m.files[chr(65)+chr(58)+chr(92)+f.name]=f.read_bytes()
u=m.u
up,stock,h=fixture(m)
u.mem_write(0x11e1f410,fw[0x11e1f410-BASE:])
for a in (0x10419000,0x1053d000):
    if not any(lo<=a<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(a,4096)
rbuf=tmp+0x9000
response=[]
def capture(u,a,size,d):
    r=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
    if a==0x1041998a:
        assert r[:3]==[rbuf,0x2001,5] and not m.word(u.reg_read(UC_ARM_REG_SP))
        response.append((r[1],struct.unpack('<5I',u.mem_read(r[3],20))))
    else:
        assert r==[19,rbuf,23,24]
        response.append('stock')
    u.reg_write(UC_ARM_REG_R0,0)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for a in (0x1041998a,0x1053d676):u.hook_add(UC_HOOK_CODE,capture,None,begin=a,end=a)
def send(op,args,length=32):
    data=struct.pack('<IHHI5I',length,1,op,0x51,*args)
    u.mem_write(rbuf,data)
    assert m.call(fn,19,rbuf,23,24)==0 and u.mem_read(rbuf,len(data))==data
    return response.pop()
for args,size in [((0xfeed,0,TAG,0,0),16),((0xfeed,0,0,0,0),32),((0xfeed,0,TAG,0,2),32),((0xfee1,0,0,0,0),32)]:
    assert send(0x94fd,args,size)=='stock'
assert send(0x94fd,(0xfeed,88,TAG,0,0))[1]==(0x201d,0,0,0,0)
assert send(0x94fd,(0xfeed,1,TAG,0,0))[1][0]==0x2019
up()
m.word(0xc180afc8,tmp+32)
def pick(keys):
    assert click(m)==0
    m.word(0xd0395ee4,0)
    assert m.menu(*keys,'ok')==0
def observe():
    st=m.word(state+4)
    pipe=m.word(st+0x1334)
    def snap():return [bytes(u.mem_read(p,n)) for p,n in [(st,0x1680),(pipe,0x46d8),(0x20380000,0x6000)]]
    before=snap()
    ans=read_lut(send)
    assert before==snap()
    return ans
pick(['right']*5)
q=np.frombuffer((xa.HERE/'ir2/IRVIBES.D4P').read_bytes()[416:800],'<i2').reshape(6,32)
assert np.repeat(q&4095,2,axis=0).astype('<u2').tobytes()==bytes(u.mem_read(0x20381400,768))
ir=observe()
print(ir)
assert ir['saved_name']=='IRVIBES.Z3D' and ir['profile_crc32']=='0x445f8210'
for b in ('bank0','bank1'):
    assert ir[b]['computed_vs_stock']==ir[b]['readback_vs_stock']==58 and ir[b]['readback_vs_computed']==0
m.word(0xc18c0608,256)
assert observe()['pages'][6][0]==0x2019
m.word(0xc18c0608,0)
up(0,True,reset=False)
assert observe()['bank0']==ir['bank0']
v=m.word(0x20381400)
m.word(0x20381400,v^1)
assert observe()['bank0']['readback_vs_computed']==1
m.word(0x20381400,v)
pick(['left']*5)
off=observe()
assert off['effect']==0 and off['bank0']['readback_vs_stock']==off['bank1']['readback_vs_stock']==0
print(off)
(xa.HERE/'report/arm-ir2.json').write_text(json.dumps(dict(sha256=sha(fw),ir=ir,off=off,passed=True,one_word_mismatch=True,unchanged=True,fixture='ARM Unicorn synthetic Live View and ISP, USB response stub'),indent=2))
