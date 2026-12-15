"""Build a separate S218 QEMU executable. Shared generated sources, objects and EXE stay intact."""
import sys,os,re,shlex,subprocess,tempfile,shutil,json
from build import ROOT,HERE,OUT,sha
emu=ROOT/'emulator/emulator'
sys.path.insert(0,str(emu))
from host_gcc import gcc_command
from run_evidence import local_qemu
b=emu/'.build/build'
arm=b.parent/'qemu-10.2.4/hw/arm'
env=os.environ.copy()
env['PATH']=r'C:\msys64\mingw64\bin;C:\msys64\usr\bin;'+env['PATH']
gcc=gcc_command('C:/msys64/mingw64/bin/gcc.exe')+['-m64']
bn=(b/'build.ninja').read_text()
obj='libqemu-arm-softmmu.a.p/hw_arm_nikon-z50-display.c.obj'
args=shlex.split(re.search('build '+re.escape(obj)+r':.*?\n(?: [^\n]+\n)*? ARGS = ([^\n]+)',bn)[1])
args=[re.sub('^.*?/\\.build/qemu-10\\.2\\.4(?=/|$)','../qemu-10.2.4',a,flags=re.I) for a in args]
with tempfile.TemporaryDirectory() as tmp:
    t=type(b)(tmp)
    src=arm/'nikon-z50-display.c'
    model=arm/'nikon-z50-h264.h'
    h=model.read_text()
    assert h.count('    x264_picture_t in, out;')==1
    h=h.replace('static bool z50_h264_nv12(', '#include "rec_model.h"\nstatic bool z50_h264_nv12(')
    h=h.replace('    x264_picture_t in, out;', '''    if (!rec_filter(buf,pic_w,pic_h,stride,h->frames)) {
        fprintf(stderr,"Z50_REC_INVALID\\n");
        return false;
    }
    x264_picture_t in, out;''')
    (t/model.name).write_text(h)
    lcd='--lcd' in sys.argv
    display=src.read_text()
    if lcd:
        anchor='    /* Optional live preview bridge:'
        assert display.count(anchor)==1
        display=display.replace(anchor,(HERE/'preview_dma.inc').read_text(encoding='utf-8-sig')+'\n'+anchor)
    (t/src.name).write_text(display)
    for name in ['rec_model.h','cube3d.h','nv12.h']:shutil.copyfile(HERE/name,t/name)
    print('compile',flush=True)
    subprocess.run([*gcc,'-DZ50_HAVE_X264','-DZ50_HAVE_JPEG',*args,'-O3','-Wno-unused-function','-iquote','../qemu-10.2.4/hw/arm','-o',t/'rec.obj','-c',t/src.name],cwd=b,env=env,check=True)
    rsp=(b/'qemu-system-arm.exe.z50.rsp').read_text()
    assert rsp.count(obj)==1 and 'libx264.a' in rsp
    (t/'rec.rsp').write_text(rsp.replace(obj,(t/'rec.obj').as_posix()))
    exe=t/('qemu-z50-rec-lcd.exe' if lcd else 'qemu-z50-rec.exe')
    print('link',flush=True)
    subprocess.run([*gcc,'-o',exe,'@'+str(t/'rec.rsp')],cwd=b,env=env,check=True)
    subprocess.run([exe,'--version'],env=env,check=True)
    assert b'Z50_REC_GRADE' in exe.read_bytes()
    shutil.copyfile(exe,OUT/exe.name)
    info={f.name:sha(f.read_bytes()) for f in [src,model,HERE/'rec_model.h',HERE/'nv12.h',HERE/'cube3d.h',exe]}
    if lcd: info['preview_dma.inc']=sha((HERE/'preview_dma.inc').read_bytes())
    (OUT/('lcd-build.json' if lcd else 'rec-build.json')).write_text(json.dumps(info,indent=2))
    print(info)

