"""Run compiled S144 derivative with Unicorn. File, task, key and settings services are fixtures."""
import json
import struct
import sys
import unittest
from build import CARD, ROOT, HERE, EG, BASE, sha
sys.path.insert(0,str(ROOT/'emulator/emulator'))
from test_apps_s142 import Camera
from test_apps_s140 import STACK, STOP, COLOR
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
from PIL import Image
import numpy as np

raw=EG.read_bytes()
meta=json.loads(EG.with_suffix('.json').read_text())
assert sha(raw)==meta['sha256']
symbols=meta['symbols']
card={'A:\\'+p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
config='A:\\Z50MENU.TXT'
state=0xd0395ef0
tmp=0xc1000000
evidence={'sha256':sha(raw),'fixture':'Unicorn. Mocked files, settings, RTOS, input, OSD buffers, row index, size service and display readiness.'}


class Lab(Camera):
    def __init__(self):
        super().__init__(card['A:\\LEVEL.NKA'],card)
        self.movie=1
        self.sets=[]
        self.quality=1
        self.row=0
        self.events=[]
        self.shots={}
        u=self.u
        for lo,hi in [(0x11e10000,0x11e22000),(0x100e1000,0x100e4000),(0x10112000,0x10114000),
                      (0x10354000,0x10355000),(0x10429000,0x1042a000),(0x10645000,0x10646000),
                      (0x1024b000,0x1024c000),(0x10266000,0x10269000),(0x1063b000,0x1063d000),
                      (0x100c4000,0x100c5000),(0x1041e000,0x1041f000),(tmp,tmp+65536),
                      (0xc24df000,0xc24e0000),(0xc201d000,0xc201f000),(0xc202d000,0xc202e000),(0xd038c000,0xd038d000),(0x20380000,0x20400000),
                      (0x24050000,0x24053000),(0x20140000,0x20144000)]:
            for a in range(lo,hi,4096):
                if not any(l<=a<=h for l,h,_ in u.mem_regions()): u.mem_map(a,4096)
                if BASE<=a<BASE+len(raw): u.mem_write(a,raw[a-BASE:a-BASE+4096])
        self.word(0xc24df5f4,1)
        for name,a in [('size',0x1041e108),('getrow',0x103542dc),('getq',0x100c487c),
                       ('ready',0x102668ae),('end',0x1005223c)]:
            u.hook_add(UC_HOOK_CODE,self.service,name,begin=a,end=a)
        self.on_wait=self.script

    def service(self,u,addr,size,name):
        regs=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        x,y,z,_=regs
        result=0
        if name=='setting':
            assert x==0x158e
            result=self.movie
        elif name=='getrow': u.mem_write(y,bytes([self.row]))
        elif name=='getq':
            assert x==0xb04
            self.word(y,self.quality)
            result=1
        elif name=='size':
            assert x==0xc1834f78 and z==3
            self.sets.append(struct.unpack('<3I',u.mem_read(y,12)))
        elif name=='end': u.emu_stop();return
        elif name!='ready': return super().service(u,addr,size,name)
        u.reg_write(UC_ARM_REG_R0,result)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

    def call(self,at,*args,end=STOP):
        u=self.u
        for i,v in enumerate(args): u.reg_write(UC_ARM_REG_R0+i,v)
        u.reg_write(UC_ARM_REG_LR,STOP|1)
        u.reg_write(UC_ARM_REG_SP,STACK+0xe0000)
        try: u.emu_start(at|1,end,count=180000000)
        except Exception:
            print('PC',hex(u.reg_read(UC_ARM_REG_PC)), 'LR',hex(u.reg_read(UC_ARM_REG_LR)))
            raise
        assert u.reg_read(UC_ARM_REG_PC)==end,hex(u.reg_read(UC_ARM_REG_PC))
        assert u.reg_read(UC_ARM_REG_SP)==STACK+0xe0000
        return u.reg_read(UC_ARM_REG_R0)

    def script(self,m,n):
        if self.waits[-1]==100: self.keys();return
        if not self.events: raise AssertionError('out of input')
        k=self.events.pop(0)
        if k.startswith('@'):
            self.shots[k]=[self.text(i) for i in range(15)]
            pix=np.frombuffer(self.osd()[0],np.uint8).reshape(480,360,4).astype(float)
            y=pix[:,:,:2].reshape(480,720)-16
            cb,cr=[pix[:,:,i].repeat(2,1)-128 for i in (2,3)]
            rgb=np.stack([1.164*y+1.596*cr,1.164*y-.392*cb-.813*cr,1.164*y+2.017*cb],axis=-1)
            Image.fromarray(rgb.clip(0,255).astype('uint8')).save(HERE/'report'/(k[1:]+'.png'))
            k=''
        self.keys(*([k] if k else []))

    def menu(self,*keys):
        self.events=['']+[item for key in keys for item in (key,'')]
        v=self.call(symbols['sd_menu'])
        assert not self.position
        assert self.osd()==self.camera_picture
        assert sum(1 if x=='sus' else -1 for x,_,_ in self.svc)==0
        return v

    def parse(self):
        self.p=self.malloc(16384)
        return self.call(symbols['sd_read_menu'],self.p)

    def choose(self,i):
        return self.call(symbols['sd_apply'],self.p+160+16*i)

    def rates(self):
        self.call(0x103543c4,tmp,tmp+64,0,0)
        return struct.unpack('<HHIIIIII',self.u.mem_read(tmp+64,28))

    def tone(self,processor=0):
        self.word(tmp+4,processor)
        self.u.mem_write(tmp+64,struct.pack('<6I',*([tmp+128]*6)))
        self.call(0x100e271e,tmp,tmp+64)
        return [bytes(self.u.mem_read(0x20383900+processor*0x40000+0x1a0*i,412)) for i in range(6)]

    def display(self):
        # Re-enter at the original call with panel table and object fixture.
        self.word(tmp+28,tmp+64)
        self.word(tmp+68,0x4000)
        self.word(tmp+72,0x10000)
        self.word(STACK+0xe0000,0x1063b618)
        self.u.reg_write(UC_ARM_REG_R4,tmp)
        self.call(0x1024b1aa,0,1,0x1063b598,0,end=0x1024b1b4)
        return bytes(self.u.mem_read(0x24050100,192))


class Test(unittest.TestCase):
    def test_native_links(self):
        from build import SOURCE
        old=SOURCE.read_bytes()
        for page,count,slot,callback in [(0xd1,28,63,0x11e17a95),(0xf4,40,64,symbols['sd_picture'])]:
            off=0x11d87f74+24*page+12-BASE
            r,e,f=struct.unpack_from('<III',raw,off)
            ro,eo,fo=struct.unpack_from('<III',old,off)
            self.assertEqual(f,fo+1)
            self.assertEqual(raw[r-BASE:r-BASE+count*28],old[ro-BASE:ro-BASE+count*28])
            self.assertEqual(raw[e-BASE:e-BASE+count*4],old[eo-BASE:eo-BASE+count*4])
            self.assertEqual(struct.unpack_from('<I',raw,r-BASE+count*28)[0],slot)
            t=struct.unpack_from('<I',raw,e-BASE+count*4)[0]
            for i in [6,7,12]:
                self.assertEqual(struct.unpack_from('<I',raw,t-BASE+16*i+4)[0],callback)
        m=Lab()
        m.word(0xd0395eec,0x31434950)
        self.assertEqual(m.menu('@shortcut','menu'),0)
        self.assertIn('PICTURE CONTROL',m.shots['@shortcut'][1])
        self.assertEqual(m.word(0xd0395eec),0)

    def test_custom_and_reload(self):
        m=Lab()
        m.files[config]=b'Z50MENU 1\r\ntheme|ICE|MY Z50\r\npage|MY MOVIE\r\nrate|132/111|TEST\r\nend'
        self.assertEqual(m.menu('@custom','ok','','menu'),0)
        self.assertEqual(m.rates()[-2:],(132000000,111000000))
        self.assertIn('MY MOVIE',m.shots['@custom'][1])
        m.files[config]=card[config]
        self.assertEqual(m.menu('@reloaded','menu'),0)
        self.assertIn('VIDEO',m.shots['@reloaded'][1])
        evidence['custom_mbps']=[132,111]

    def test_parse(self):
        m=Lab()
        self.assertEqual(m.parse(),21)
        text=card[config]
        for bad in (b'',text[:-5],text+b'junk',text.replace(b'OG25',b'4176'),text.replace(b'144/120',b'181/120'),
                    text.replace(b'144/120',b'70/120'),text.replace(b'CINE.NKC',b'../A.NKC'),b'X'*8193,
                    text.replace(b'LOG10',b'\0'),text.replace(b'GOLD',b'GREEN'),text.replace(b'end',b'page|EMPTY\nend'),
                    text.replace(b'end',b'view|ON|X\n'*128+b'end')):
            m.files[config]=bad
            self.assertGreater(m.menu(),0x7fffffff)
        del m.files[config]
        self.assertEqual(m.menu(),2**32-10)
        self.assertEqual(m.word(state),0)

    def test_buttons(self):
        m=Lab()
        self.assertEqual(m.menu('@video','right','@picture','ok','@log','right','ok','@view','menu'),0)
        self.assertIn('VIDEO',m.shots['@video'][1])
        self.assertIn('*',m.shots['@log'][3])
        self.assertIn('*',m.shots['@view'][3])
        evidence['screens']=m.shots

    def test_app(self):
        m=Lab()
        self.assertEqual(m.menu('left','left','ok','@levels','menu'),0)
        self.assertIn('RGB LEVELS',m.shots['@levels'][13])
        self.assertEqual(list(m.live),[m.base])
        self.assertEqual(m.parse(),21)
        m.files['A:\\LEVEL.NKA']=card['A:\\LEVEL.NKA'][:-1]+b'X'
        self.assertEqual(m.choose(15),2**32-14)

    def test_modes(self):
        for i,rate in enumerate([5,4,5,4]):
            m=Lab()
            self.assertEqual(m.menu(*(['down']*i+['ok'])),0)
            self.assertEqual(m.sets[-1],(2,rate,0))
            self.assertEqual(m.word(0xd0395ec0),0x3154474f if i<2 else 0)
            evidence['mode'+str(i)]=m.sets

    def test_bitrate(self):
        m=Lab()
        self.assertEqual(m.parse(),21)
        rows=[]
        for q in (0,1,2):
            m.quality=q
            orig=m.rates()
            for i,v in enumerate([(144,120),(120,100),(72,60)]):
                self.assertEqual(m.choose(4+i),0)
                row=m.rates()
                self.assertEqual(row[:6],orig[:6])
                self.assertEqual(row[-2:],tuple(x*1000000 for x in v))
                rows.append(row)
            m.choose(7)
            self.assertEqual(m.rates(),orig)
        m.row=6
        orig=m.rates()
        m.choose(4)
        self.assertEqual(m.rates(),orig)
        evidence['rates']=rows

    def test_log(self):
        m=Lab()
        self.assertEqual(m.parse(),21)
        original=m.display()
        self.assertEqual(original,raw[0x1063b598-BASE:0x1063b658-BASE])
        self.assertEqual(m.choose(8),0)
        self.assertEqual(m.display(),original)
        before=m.tone()
        self.assertEqual(m.choose(13),0)
        changed=m.display()
        self.assertNotEqual(changed,original)
        self.assertEqual(before,m.tone())
        evidence['display']={'before':struct.unpack('<32H',original[:64]),'after':struct.unpack('<32H',changed[:64])}
        for i,name in enumerate(['LOG10','LOG12','CINE','WARM']):
            self.assertEqual(m.choose(8+i),0)
            data=card['A:\\'+name+'.NKC']
            for proc in [0,1]:
                for j,v in enumerate(m.tone(proc)):
                    start=16+412*(j//2)
                    self.assertEqual(v,data[start:start+412])
        self.assertEqual(m.display(),original)
        prev=m.tone()
        m.files['A:\\LOG10.NKC']=data[:-1]
        self.assertGreater(m.choose(8),0x7fffffff)
        self.assertEqual(m.tone(),prev)
        m.movie=0
        m.word(0xc24df5f4,0)
        self.assertEqual(m.tone(),[bytes(412)]*6)
        self.assertGreater(m.choose(0),0x7fffffff)
        m.movie=1
        m.word(0xc24df5f4,1)
        self.assertEqual(m.choose(12),0)
        self.assertEqual(m.tone(),[bytes(412)]*6)


if __name__=='__main__':
    result=unittest.main(verbosity=2,exit=False).result
    evidence['tests']=result.testsRun
    evidence['passed']=result.wasSuccessful()
    (HERE/'report/unicorn.json').write_text(json.dumps(evidence,indent=2)+'\n')
    sys.exit(not result.wasSuccessful())
