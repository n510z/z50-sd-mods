"""XW stub tests in Unicorn (native EG code + the XW stubs; RAM state is a fixture, not a camera).
   py -3.12 -B test_w.py
"""
from pathlib import Path
import sys,json,struct,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'../../emulator/tools'))
import s125_scaler_probe as sp
from z50_native import Context,RAM,STACK,STOP
from unicorn.arm_const import *
B=0x10020000
XW=(D/'out/EG1630XW.BIN').read_bytes()
XV=(D.parent/'sd-menu-xv/out/EG1630XV.BIN').read_bytes()
build=json.loads((D/'report/build.json').read_text())
assert hashlib.sha256(XW).hexdigest()==build['sha']
WIDE,SDM1,COLD,S=0x39303457,0x314d4453,0xd0395000,0xc1900000
report={'sha256':build['sha']}
def ctx(img,wreg=0,target=None):
 c,_=sp.base_context(img)   # maps the PRM page 0xd038c000 and the cache-clean service
 for a in (0xd038e000,COLD,S,S+0x1000):c.map(a,0x1000)
 c.word(0xd038eae8,wreg)
 if target is not None:
  c.word(COLD+0xef0,SDM1);c.word(COLD+0xef4,S);c.word(S,SDM1);c.word(S+0x168c,target)
 return c
def afn(img,w,h,ow,oh,y=6,**k):
 c=ctx(img,**k)
 c.call(0x10127c8e,(w,h,w,h,8,y,ow,oh,ow,oh,0,RAM))
 f=struct.unpack('<8I',c.u.mem_read(RAM,32))
 sx=lambda v,b:((v&((1<<b)-1))^(1<<(b-1)))-(1<<(b-1))
 return dict(origin=[round(sx(f[0],31)/65536,3),round(sx(f[1],31)/65536,3)],step=[round((f[2]&0xffffff)/65536,5),round((f[5]&0xffffff)/65536,5)],out=[f[6]&0x7fff,(f[6]>>16)&0x3fff],words=f)
# 1. WI AFN table
stock=afn(XV,3988,2656,4096,2304,wreg=WIDE,target=6)
r={}
for name,k in [('mode5',dict(wreg=WIDE,target=5)),('mode6',dict(wreg=WIDE,target=6)),('mode6_no_state',dict(wreg=WIDE)),('no_wide_tag',dict(wreg=0,target=6))]:
 r[name]=afn(XW,3988,2656,4096,2304,**k)
assert r['mode5']['words']==stock['words'] and r['mode6_no_state']['words']==stock['words'] and r['no_wide_tag']['words']==stock['words']
m6=r['mode6']
assert m6['out']==[4096,2304] and abs(m6['step'][0]-m6['step'][1])<0.001,m6
assert abs(m6['origin'][1]-(6+(2656-2243)//2))<1.5 and m6['origin'][0]==stock['origin'][0],m6
last=m6['origin'][1]+m6['step'][1]*2303
assert last<6+2656,last
# other outputs untouched even in mode 6 (Guard 3840x2560, UHD 3840x2160, FHD)
for ow,oh,h in [(3840,2560,2656),(3840,2160,2236),(1920,1080,1058)]:
 assert afn(XW,3988,h,ow,oh,wreg=WIDE,target=6)['words']==afn(XV,3988,h,ow,oh,wreg=WIDE,target=6)['words'],(ow,oh)
report['afn']=dict(stock_xv=dict(step=stock['step'],origin=stock['origin']),mode5=dict(step=r['mode5']['step'],origin=r['mode5']['origin']),
 mode6=dict(step=m6['step'],origin=m6['origin'],last_source_row=round(last,1),pixel_aspect=round(m6['step'][0]/m6['step'][1],4)),others='unchanged')
# 2. tkhd width (runs native 0x10414b00 BE16 writer)
def tkhd(w,h,**k):
 c=ctx(XW,**k)
 base=RAM+0x2000
 c.word(base+0x430,w);c.word(base+0x434,h);c.write(base+0x12d,b'\xee\xee')
 u=c.u
 u.reg_write(UC_ARM_REG_R4,base);u.reg_write(UC_ARM_REG_SP,STACK+0xf0000);u.reg_write(UC_ARM_REG_LR,STOP|1)
 u.emu_start(0x102c49be|1,0x102c49ca,timeout=2000000,count=20000)
 assert u.reg_read(UC_ARM_REG_PC)==0x102c49ca and u.reg_read(UC_ARM_REG_SP)==STACK+0xf0000 and u.reg_read(UC_ARM_REG_R4)==base
 return struct.unpack('>H',bytes(u.mem_read(base+0x12d,2)))[0]
t={'mode5_4096':tkhd(4096,2304,wreg=WIDE,target=5),'mode6_4096':tkhd(4096,2304,wreg=WIDE,target=6),
   'wide_lost_target':tkhd(4096,2304,wreg=WIDE),'uhd':tkhd(3840,2160,wreg=0,target=0),'og25':tkhd(3840,2560,wreg=0,target=3),
   'og30':tkhd(3216,2160,wreg=0,target=2),'fhd':tkhd(1920,1080)}
assert t=={'mode5_4096':3456,'mode6_4096':4096,'wide_lost_target':3456,'uhd':3840,'og25':3840,'og30':3216,'fhd':1920},t
report['tkhd_width']=t
# 3. snippets that end by jumping back into native code
def run(img,start,ends,regs,setup=None,stack=()):
 c=ctx(img)
 if setup:setup(c)
 u=c.u
 sp=STACK+0xf0000
 for i,v in enumerate(stack):c.word(sp+4*i,v)
 u.reg_write(UC_ARM_REG_SP,sp)
 for r,v in regs.items():u.reg_write(r,v)
 hit=[]
 def stop(uc,a,n,_):
  hit.append(a);uc.emu_stop()
 from unicorn import UC_HOOK_CODE
 for e in ends:u.hook_add(UC_HOOK_CODE,stop,begin=e,end=e)
 u.emu_start(start|1,0,timeout=2000000,count=5000)
 assert hit,hex(u.reg_read(UC_ARM_REG_PC))
 return hit[0],c
# MOD01
def mod01(img,arg):
 def setup(c):
  c.write(RAM+0x100,arg+b'\0');c.write(RAM+0x200,b'OG25\0')
 end,c=run(img,0x11e13fc4,(0x11e13fce,0x11e13fd0,0x11e1412c),{UC_ARM_REG_R0:RAM+0x100,UC_ARM_REG_R1:RAM+0x200,UC_ARM_REG_R6:RAM+0x100,UC_ARM_REG_R8:RAM+0x400},setup)
 mode=c.read_word(RAM+0x50c)
 label=bytes(c.u.mem_read(c.u.reg_read(UC_ARM_REG_R3),24)).split(b'\0')[0] if end==0x11e13fd0 else None
 return hex(end),mode,label
m={a.decode():mod01(XW,a) for a in (b'OG25',b'OG25:72/60',b'OG25:72/61',b'OG25:72/62')}
assert m['OG25'][0]=='0x11e13fce' and m['OG25:72/62'][0]=='0x11e1412c'
assert m['OG25:72/60']==('0x11e13fd0',5,b'OG 4096x2304 TAG') and m['OG25:72/61']==('0x11e13fd0',6,b'16x9 4096x2304 25p'),m
assert mod01(XV,b'OG25:72/61')[0]=='0x11e1412c' and mod01(XV,b'OG25:72/60')[:2]==('0x11e13fd0',5)
report['mod01']={k:dict(next=v[0],mode=v[1],label=v[2].decode() if v[2] else None) for k,v in m.items()}
# sd_apply / route / commit / frame: XW must equal XV for 0..5, and treat 6 as 5
def sd_apply(img,mode):return run(img,0x11e14b5e,(0x11e14b62,0x11e14b68),{UC_ARM_REG_R3:mode})[0]
def route(img,mode):
 e,c=run(img,0x11e14404,(0x11e14408,),{UC_ARM_REG_R0:mode,UC_ARM_REG_R1:0x77})
 return e,c.u.reg_read(UC_ARM_REG_R5),c.u.reg_read(UC_ARM_REG_R9)
def commit(img,mode,busy=0):
 e,c=run(img,0x11e14464,(0x11e14468,0x11e144e6),{UC_ARM_REG_R4:busy},stack=(mode,))
 return e,hex(c.read_word(0xd038eae8))
def frame(img,mode):return run(img,0x11e153ac,(0x11e153b2,0x11e153be),{UC_ARM_REG_R2:mode})[0]
res={}
for mode in range(0,8):
 for fn in (sd_apply,route,frame):
  a=fn(XW,mode);b=fn(XV,5 if mode==6 else mode)
  assert a==b,(fn.__name__,mode,a,b)
 for busy in (0,1):
  assert commit(XW,mode,busy)==commit(XV,5 if mode==6 else mode,busy),(mode,busy)
 res[mode]=dict(sd_apply=hex(sd_apply(XW,mode)),route_r5=route(XW,mode)[1],frame=hex(frame(XW,mode)),commit=commit(XW,mode)[1])
assert res[6]==res[5] and res[5]['commit']==hex(WIDE) and res[3]['commit']=='0x0'
report['mode_sites']=res
# badge
def badge(img,**k):
 def setup(c):
  c.word(0xd038eae8,k.get('wreg',0))
  if 'target' in k:
   c.word(COLD+0xef0,SDM1);c.word(COLD+0xef4,S);c.word(S,SDM1);c.word(S+0x168c,k['target'])
 e,c=run(img,0x11e1fa2a,(0x11e155f0,),{UC_ARM_REG_R0:0x10,UC_ARM_REG_R1:0x11,UC_ARM_REG_R12:0x12},setup)
 u=c.u
 assert [u.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R12)]==[0x10,0x11,0x12] and u.reg_read(UC_ARM_REG_SP)==STACK+0xf0000
 txt=lambda a:bytes(u.mem_read(a,11)).decode()
 return txt(u.reg_read(UC_ARM_REG_R3)),txt(u.reg_read(UC_ARM_REG_R2))
bd={'og25':badge(XW,wreg=0,target=3),'mode5':badge(XW,wreg=WIDE,target=5),'mode6':badge(XW,wreg=WIDE,target=6),'wide_lost_target':badge(XW,wreg=WIDE)}
assert bd['og25'][0]==badge(XV,wreg=0)[0] and bd['mode5'][0]=='OG 4096 TAG' and bd['mode6'][0]=='4K 16x9 25P' and bd['wide_lost_target'][0]=='OG 4096 TAG'
assert all(v[1]=='XW 2160 30P' for v in bd.values())
report['badge']={k:dict(p25=v[0],p30=v[1]) for k,v in bd.items()}
(D/'report/tests.json').write_text(json.dumps(report,indent=1,default=str))
print(json.dumps(report,indent=1,default=str))
print('OK')
