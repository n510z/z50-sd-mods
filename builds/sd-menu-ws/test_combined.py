"""Execute WS: tile OK, choose Infrared, close, run real LCD worker, deliver the Nikon table upload."""
from test_menu import *
from test_library import boot,tile
from test_live import LCD

def test_combined():
    tasks=[]
    old=Lab.service
    def stub(self,u,addr,size,name):
        if name not in ('cre','sta'):return old(self,u,addr,size,name)
        if name=='cre':tasks.append(self.word(u.reg_read(UC_ARM_REG_R0)+8))
        u.reg_write(UC_ARM_REG_R0,27 if name=='cre' else 0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    Lab.service=stub
    try:
        m,_,_,_=boot({'A:\\MONITOR.ON':b'1','A:\\HUE32.ON':b'1',
            'A:\\IRVIBES.H32':(HERE/'out/hue/IRVIBES.H32').read_bytes()},1)
    finally:Lab.service=old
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
    assert tasks==[symbols['monitor_task']],tasks
    m.word(0xc182c574,0)
    m.word(LCD+0x2440,col)
    m.word(LCD+0x24c0,alpha)
    m.word(alpha,0xffffffff)
    saved=[]
    def frame(machine,n):
        assert machine.waits[-1]==60
        saved.append(u.reg_read(UC_ARM_REG_LR))
        u.emu_stop()
    m.on_wait=frame
    u.reg_write(UC_ARM_REG_SP,STACK+0x90000)
    u.emu_start(tasks[0],0x1005223c,count=180000000)
    assert len(saved)==1 and m.word(alpha)==0xffffffff and m.word(alpha+4)==0xfefefefe
    Y,Y2,Cb,Cr=bytes(u.mem_read(col+8,4))
    rgb=[round(1.164*(Y-16)+1.596*(Cr-128)),round(1.164*(Y-16)-.392*(Cb-128)-.813*(Cr-128)),round(1.164*(Y-16)+2.017*(Cb-128))]
    print('LCD after exit',rgb,flush=True)
    assert rgb[0]>230 and rgb[1]<40 and rgb[2]<85
    ctx=u.context_save()
    data=tmp+1024
    ptr=tmp+512
    h=tmp+32
    m.word(h+4,0)
    u.mem_write(data,raw[0x1154f750-BASE:0x1154f750-BASE+1408])
    for i in range(22):m.word(ptr+4*i,data+i*64)
    m.call(symbols['sd_hue'],h,ptr)
    assert m.word(0x20381400)!=0x01000100
    u.context_restore(ctx)
    u.reg_write(UC_ARM_REG_R0,0)
    u.emu_start(saved[0]|1,0x1005223c,count=180000000)
    assert u.reg_read(UC_ARM_REG_PC)==0x1005223c and len(saved)==1
    assert m.word(alpha)==0xffffffff and bytes(u.mem_read(alpha+4,345596))==bytes(345596)
    assert u.mem_read(y,len(yy))==yy and u.mem_read(uv,len(cc))==cc
    result=dict(sha256=sha(raw),passed=True,method='WS ARM Unicorn, simulated services and ISP upload, synthetic green NV12 frame, no camera or file recording',lcd_after_exit=rgb,task_stopped_after_isp_upload=True,source_unchanged=True)
    print(result)
    (HERE/'report/combined.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':test_combined()
