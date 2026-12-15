from test_tags import *
from unicorn import UC_HOOK_CODE
xx=(D.parent/'sd-menu-xx/out/EG1630XX.BIN').read_bytes()
assert XW[0x10127c8e-B:0x10127c8e-B+12]==XV[0x10127c8e-B:0x10127c8e-B+12]
GUARD=0x52353247
def desc(img,idx,site,guard,wide,t):
 c=ctx(img,wreg=wide,target=t)
 c.word(0xd038eae4,guard)
 u=c.u
 end={0x10122e18:0x10122d92,0x101262f0:0x1012639a,0x101253ec:0x101253f6}[site]
 sp=STACK+0xf0000
 u.reg_write(UC_ARM_REG_SP,sp)
 for j in range(13):u.reg_write(UC_ARM_REG_R0+j,0)
 for reg,v in [(1,RAM+0x4000 if site==0x101253ec else 1),(2,RAM+0x2000),(3,idx),(4,RAM),(7,1),(10,0x12345678),(11,0x99001122),(12,0x10001000)]:
  u.reg_write(UC_ARM_REG_R0+reg,v)
 u.reg_write(UC_ARM_REG_LR,0x44440001)
 u.emu_start(site|1,end,count=800)
 assert u.reg_read(UC_ARM_REG_PC)==end and u.reg_read(UC_ARM_REG_SP)==sp and u.reg_read(UC_ARM_REG_LR)==0x44440001
 assert [u.reg_read(UC_ARM_REG_R0+i) for i in (10,11,12)]==[0x12345678,0x99001122,0x10001000]
 if site==0x101253ec:return struct.unpack('<H',u.mem_read(RAM+0x4000,2))[0]
 return [struct.unpack('<HH',u.mem_read(RAM+x,4)) for x in [0x1e,0x22,0x26,0x38,0x3c]]
out=[]
for guard,wide,t in [(GUARD,WIDE,6),(GUARD,WIDE,5),(GUARD,0,3),(0,0,2),(0,WIDE,6),(GUARD,WIDE,None),(GUARD,0,6)]:
 for idx in range(5):
  for site in (0x10122e18,0x101262f0,0x101253ec):
   old=desc(xx,idx,site,guard,wide,t)
   result=desc(XW,idx,site,guard,wide,t)
   if site!=0x101253ec and guard and wide and t==6:
    assert old==[(3992,2660),(3992,2660),(4,2),(2,2),(3988,2656)],old
    assert result==[(3992,2248),(3992,2248),(4,208),(2,2),(3988,2244)],result
    a=afn(XW,*result[4],4096,2304,y=2,wreg=wide,target=t)
    sx,sy=a['step']
    assert abs(1-sx/sy)<.001
   else:assert result==old,(idx,site,old,result)
   out.append(dict(site=hex(site),row=idx,guard=guard,wide=wide,target=t,old=old,new=result))
(D/'report/descriptors.json').write_text(json.dumps(dict(sha=build['sha'],physical=False,cases=out,afn=a),indent=1))
print('descriptors OK',len(out),a)
