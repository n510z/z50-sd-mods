"""Run each patched entry, then dispatch its generated OK event with mocked UI services."""
from test_mods import *
def run():
    result={'sha256':sha(raw),'method':'Unicorn with mocked original initializers, label setter, RTOS and NKA task scheduling','roots':{}}
    for index,(slot,ctx,old,stock,count) in enumerate([
        (0x1067d878,0xc187bcf8,0x1042b6c8,28,8),
        (0x1067cb30,0xc187eae8,0x1043e416,34,8),
        (0x1067e818,0xc187d0d8,0x1046e3a6,41,2),
        (0x1067db70,0xc187c040,0x1042d422,40,1),
        (0x1067d8b4,0xc187bd58,0x11e17d84,16,4)]):
        m=lab()
        m.movie=int(index!=1)
        for f in (HERE/'out/addon').iterdir():m.files['A:\\'+f.name]=f.read_bytes()
        u=m.u
        def maprom(a,n):
            for x in range(a&~4095,a+n,4096):
                if not any(l<=x<=h for l,h,_ in u.mem_regions()):
                    u.mem_map(x,4096)
                    if BASE<=x<BASE+len(raw):u.mem_write(x,raw[x-BASE:x-BASE+4096])
        base=0x11d8936c+ctx-0xc187bd58
        for x in [ctx,base,slot,old,0x10413658]:maprom(x,24)
        u.mem_write(ctx,raw[base-BASE:base-BASE+24])
        for i,n in [(12,28),(16,4)]:maprom(m.word(ctx+i),stock*n)
        calls=[]
        def stub(u,a,size,data):
            x,y=[u.reg_read(reg) for reg in (UC_ARM_REG_R0,UC_ARM_REG_R1)]
            if a==old:assert x==tmp and y==37
            elif a==0x10413658:
                val=bytes(u.mem_read(x,26)).split(b'\0')[0]
                u.mem_write(m.word(0xc201d9cc+12*y),val+b'\0')
            calls.append(a)
            u.reg_write(UC_ARM_REG_R0,77 if a==old else 0)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
        for a in [old,0x10413658,0x11e179ec]:u.hook_add(UC_HOOK_CODE,stub,None,begin=a,end=a)
        for i in range(16):
            p=m.malloc(52)
            u.mem_write(p,bytes(52))
            m.word(0xc201d9cc+12*(0x42+i),p)
        def mount(k):
            m.word(tmp+40,ctx)
            assert m.call(m.word(slot),tmp,37,0,0)==77 and calls[-1]==old
            assert m.word(ctx+20)&65535==stock+k,(index,m.word(ctx+20)&65535,k)
            for off,width in [(12,28),(16,4)]:
                assert u.mem_read(m.word(base+off),stock*width)==u.mem_read(m.word(ctx+off),stock*width)
            events={}
            for i in range(stock,stock+k):
                label=m.word(m.word(ctx+12)+28*i)
                name=bytes(u.mem_read(m.word(0xc201d9cc+12*label),26)).split(b'\0')[0].decode()
                events[name]=m.word(m.word(m.word(ctx+16)+4*i)+196)
            return events
        events=mount(count)
        print(index,list(events),flush=True)
        result['roots'][hex(slot)]=list(events)
        if index==4:
            assert list(events)==['OG 25P - 144 / 120','OG 30P - 150 / 126','UHD 25P','UHD 30P']
            m.call(events['OG 25P - 144 / 120'])
            assert m.sets[-1]==(2,5,0) and m.rates()[-2:]==(144000000,120000000)
            m.files['A:\\MOD01.Z50']+=b'\n# reload'
            size=len(m.sets)
            m.call(events['UHD 30P'])
            assert len(m.sets)==size
            apply(m,'VIDEO PROFILES')
            assert mount(0)=={}
        if index<2:
            def press(label):
                m.call(events[label])
                assert calls[-1]==0x11e179ec
            press('GAMES')
            assert m.menu('@nativegames','menu')==0
            assert 'SCROLL TEST' in m.shots['@nativegames'][4]
            press('RGB TEST')
            assert m.menu('@nativeapp','menu')==0
            assert 'RGB LEVELS' in m.shots['@nativeapp'][13]
            press('GAMES')
            m.files['A:\\MOD04.Z50']+=b'\n# Changed'
            assert m.menu('menu')==2**32-37
        m.files.clear()
        assert mount(0)=={}
    result['passed']=True
    (HERE/'report/native-unit.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()

