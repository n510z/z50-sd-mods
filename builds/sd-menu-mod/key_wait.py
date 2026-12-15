"""Wait for EXMCU key-down and release without patching firmware or device state."""
import time
MASK={'up':32,'down':16,'left':64,'right':128,'ok':1<<32,
      'menu':1<<47,'i':1<<42,'rec':1<<45}

def key_wait(s,name,run,minimum=2.0,limit=16):
    mask=MASK[name]
    start=time.monotonic()
    seen=False
    while time.monotonic()-start<limit:
        run(.45)
        buttons=int.from_bytes(s.remote.memory(0xc25565e8,8),'little')
        if buttons&mask:
            seen=True
        elif seen and time.monotonic()-start>=minimum:
            run(.6)
            return True
    print('Key edge not sampled',name,flush=True)
    return False

