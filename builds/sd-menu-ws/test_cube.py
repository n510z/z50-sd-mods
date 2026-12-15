"""Exercise the exact ARM extension in Unicorn. No host pixel processing inside it."""
import itertools
import tempfile
from pathlib import Path
import unittest
import json
import numpy as np
from build import HERE, LUT, sha
from test_menu import Lab, symbols, card, tmp, raw, config
from pack_cube import pack
from reference import sample, stream, pixels, reference
from unicorn import UC_HOOK_BLOCK

result={'sha256':sha(raw),'model':'Unicorn, mocked OS/SD/LCD services'}
key='A:\\SUNSET.Z3D'


def lab():
    m=Lab()
    m.u.mem_map(0xc3400000,0x1000000)
    assert m.parse()>1
    return m


def render(m,p):
    flat=p.reshape(-1,3)
    output=[]
    for start in range(0,len(flat),8000):
        src=flat[start:start+8000]
        m.u.mem_write(tmp,src.tobytes())
        assert m.call(symbols['sd_rgb16'],tmp,len(src))==0
        output.append(bytes(m.u.mem_read(tmp,len(src)*6)))
    return np.frombuffer(b''.join(output),'<u2').reshape(p.shape)


class Cubes(unittest.TestCase):
    def test_reference(self):
        m=lab()
        rng=np.random.default_rng(50)
        corners=list(itertools.product([0,65535],repeat=3))
        splits=list(itertools.permutations([572,1100,1598]))
        p=np.concatenate((np.array(corners+splits,'<u2'),rng.integers(65536,size=(12000,3),dtype='<u2')))
        for i,name in enumerate(['SUNSET','ARCTIC']):
            self.assertEqual(m.choose(18+i),0)
            ref=reference(LUT/(name+'.cube'),p)
            actual=render(m,p)
            errors=np.abs(ref.astype(int)-actual)
            result[name]={'points':len(p),'max':int(errors.max()),'mean':float(errors.mean())}
            self.assertLessEqual(errors.max(),3)
        self.assertEqual(m.choose(20),0)
        self.assertNotEqual(m.call(symbols['sd_rgb16'],tmp,1),0)

    def test_domain_and_cross(self):
        m=lab()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'cross.cube'
            lines=['TITLE "cross"','LUT_3D_SIZE 2','DOMAIN_MIN -0.25 0.1 0','DOMAIN_MAX 1.25 0.9 1']
            for b,g,r in itertools.product([0,1],repeat=3):
                lines.append(f'{b} {r*g} {g*1.5-.25}')
            path.write_text('\n'.join(lines))
            m.files[key]=pack(path)
            self.assertEqual(m.choose(18),0)
            p=np.array(list(itertools.product([0,9000,30000,45000,65535],repeat=3)),dtype='<u2')
            actual=render(m,p)
            self.assertTrue(np.array_equal(actual[:,0],p[:,2]))
            self.assertLessEqual(abs(actual.astype(int)-reference(path,p)).max(),3)
            result['blue_to_red_exact']=True
            for text in ['LUT_1D_SIZE 2','LUT_3D_SIZE 1','LUT_3D_SIZE 66','\n'.join(lines[:-1]),
                         '\n'.join(lines+['1 1 1']),'\n'.join(lines[:-1]+['nan 1 0'])]:
                path.write_text(text)
                with self.assertRaises(ValueError): pack(path)

    def test_large(self):
        m=lab()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'identity.cube'
            path.write_text('LUT_3D_SIZE 65\n'+''.join(f'{r/64} {g/64} {b/64}\n'
                            for b,g,r in itertools.product(range(65),repeat=3)))
            m.files[key]=pack(path)
            self.assertEqual(m.choose(18),0)
            p=np.arange(65536,dtype='<u2')
            p=np.stack((p,p[::-1],p^32767),axis=-1)
            err=np.abs(render(m,p).astype(int)-p)
            self.assertLessEqual(err.max(),1)
            result['identity65_max']=int(err.max())

    def test_atomic(self):
        m=lab()
        self.assertEqual(m.choose(18),0)
        p=sample(8,8,1)
        before=render(m,p)
        data=m.files[key]
        old=dict(m.live)
        for bad in [b'',data[:-5],data+b'X',data[:500]+bytes([data[500]^1])+data[501:],data[:4]+bytes(4)+data[8:]]:
            m.files[key]=bad
            self.assertNotEqual(m.choose(18),0)
            self.assertEqual(m.live,old)
            self.assertFalse(m.position)
            self.assertTrue(np.array_equal(render(m,p),before))
        self.assertEqual(m.choose(20),0)
        self.assertLess(len(m.live),len(old))

    def test_render(self):
        m=lab()
        src=sample(72,48,3)
        m.files['A:\\INPUT.R16']=stream(src)
        self.assertNotEqual(m.choose(29),0)
        self.assertEqual(m.choose(18),0)
        self.assertEqual(m.choose(29),0)
        actual=pixels(m.written['A:\\RESULT.R16'])
        self.assertLessEqual(np.abs(actual.astype(int)-reference(LUT/'SUNSET.cube',src)).max(),3)
        m.files['A:\\RESULT.R16']=b'keep'
        self.assertEqual(m.choose(29),2**32-53)
        self.assertFalse(m.position)

    def test_preview(self):
        for fmt in (0x300004,0x300100):
            m=lab()
            y=0xc1000000+0x200000
            uv=y+720*480
            m.u.mem_map(y,0x100000)
            for off,v in [(0x110,1),(0x200,fmt),(0x204,480<<16|720),(0x240,720),
                          (0x250,720),(0x260,0),(0x210,y),(0x220,uv)]:
                m.word(0x20144000+off,v)
            yy=np.tile(np.linspace(16,235,720,dtype=np.uint8),(480,1))
            c=np.empty((480,720),np.uint8)
            c[:,::2]=np.linspace(65,186,480,dtype=np.uint8)[:,None]
            c[:,1::2]=np.linspace(70,186,360,dtype=np.uint8)
            m.u.mem_write(y,yy.tobytes()+c.tobytes())
            self.assertEqual(m.menu('right','right','@cube','ok','@selected',*(['up']*6),'ok',
                                    '@graded','ok','@original','menu','','menu'),0)
            self.assertIn('*',m.shots['@selected'][3])
            self.assertIn('3D LUT',m.shots['@graded'][0])
            self.assertIn('ORIGINAL',m.shots['@original'][0])
            self.assertEqual(bytes(m.u.mem_read(y,720*480*2)),yy.tobytes()+c.tobytes())
            self.assertNotEqual((HERE/'report/graded.png').read_bytes(),(HERE/'report/original.png').read_bytes())

    def test_cost(self):
        m=lab()
        self.assertEqual(m.choose(18),0)
        count=[0]
        def block(u,addr,size,_):
            if 0x11e18318<=addr<=0x11e1d000: count[0]+=size
        m.u.hook_add(UC_HOOK_BLOCK,block)
        render(m,sample(32,16,1))
        result['arm_block_bytes_per_pixel']=count[0]/512
        self.assertGreater(count[0],512*50)


if __name__=='__main__':
    s=unittest.main(verbosity=2,exit=False).result
    result.update(groups=s.testsRun,passed=s.wasSuccessful())
    print(result)
    (HERE/'report/cube-tests.json').write_text(json.dumps(result,indent=2))
    raise SystemExit(not s.wasSuccessful())
