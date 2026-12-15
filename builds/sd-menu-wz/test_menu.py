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
from build import SOURCE,SYM,EXPECTED
meta=dict(sha256=EXPECTED,symbols=SYM) if EG==SOURCE else json.loads(EG.with_suffix('.json').read_text())
assert sha(raw)==meta['sha256']
symbols=meta['symbols']
card={'A:\\'+p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file() and p.suffix!='.BIN'}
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
                      (0x100c4000,0x100c5000),(0x1041e000,0x1041f000),(tmp,tmp+65536),(0xc180a000,0xc180b000),(0xc18c0000,0xc18c1000),
                      (0xc24df000,0xc24eb000),(0xd038e000,0xd038f000),(0x102f2000,0x102f5000),(0x10374000,0x10375000),(0xc201d000,0xc201f000),(0xc202d000,0xc202e000),(0xd038c000,0xd038d000),(0x20380000,0x20400000),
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
        if name in ('cre','sta') and hasattr(self,'sched'): return self.sched(u,addr,size,name)
        regs=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        x,y,z,_=regs
        result=0
        if name=='memcpy' and z>=4 and ((x|y)&3):
            raise AssertionError(('C2.60 unaligned copy',hex(x),hex(y),z))
        if name=='close' and x in self.position:
            path=self.position[x][0]
            if path in self.written:
                self.files[path]=self.written[path]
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
        try: u.emu_start(at|1,end,count=320000000)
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
        if not hasattr(self,'p'):self.p=self.malloc(24000)
        return self.call(symbols['sd_read_menu'],self.p)

    def choose(self,i):
        return self.call(symbols['sd_apply'],self.p+256+20*i)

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


