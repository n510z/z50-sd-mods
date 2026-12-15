import sys,struct,json
sys.path.insert(0,r'Z:\proshivka\emulator\emulator')
sys.path.insert(0,r'Z:\proshivka\emulator\tools')
from recording_lab import RecordingLab
imgs={
 'WW':r'Z:\proshivka\open+lut\sd-menu-ww\out\EG1630WW.BIN',
 'WX':r'Z:\proshivka\open+lut\sd-menu-wy\wx\EG1630WX.BIN',
 'XB':r'Z:\proshivka\open+lut\sd-menu-xb\out\EG1630XB.BIN',
 'XD':r'Z:\proshivka\open+lut\sd-menu-xd\out\EG1630XD.BIN',
}
def setup(c,og):
    for a in (0xd0395000,0xd038e000,0xd038c000,0xc24df000,0xc24e9000,0xc18c0000,0xc1816000):
        try:c.map(a,4096)
        except Exception:pass
    c.word(0xc24df5f4,1)
    if og:
        c.word(0xd0395ec0,0x3154474f); c.word(0xd0395ec4,0x3154474f)
        c.write(0xc24e96fc,struct.pack('<III',2,4,0))
for name,p in imgs.items():
    raw=open(p,'rb').read()
    for og in (0,30):
        lab=RecordingLab(raw); setup(lab.c,og)
        for q in (0,1,2):
            r=lab.run('4k30',q)
            print(name,og,q,r.get('verdict'),r.get('native_mode'),'row',r.get('mode_record_hex'),'enc',r.get('encoder_parameters_hex'),'ms',r.get('recordable_ms'),'files',r.get('files_per_recording'),r.get('error',''))
