"""Read-only card replay: emulate the XZ input dispatcher; no synthetic JPEG.
The scheduler, file service, and downstream GUI task are fixtures.
No device I/O other than reading the files already on the SD card."""
from pathlib import Path
import sys
src=Path('test_card_settings.py').read_text()
src=src[:src.index('if old and not prior:')]
src=src.replace("Path('report/real-settings')","Path('report/sd-log-20261216-173137')")
src=src.replace("if p.is_file():m.files[FOLDER+p.name]=b'old'","if p.is_file() and p.name!='DSC_0126.JPG':m.files[FOLDER+p.name]=b'old'")
src=src[:src.index('  m.files[FOLDER+')] + r'''
# The same three camera routines used by LUTTEST on XZ. Run the stock
# dispatch and service copy. Acknowledge the scheduler wakeup only.
for page in [0x101ac000,0x10172000,0xc1f94000,0xc1817000]:
 if not any(lo<=page<=hi for lo,hi,_ in u.mem_regions()):u.mem_map(page,4096)
u.mem_write(0x101ac000,raw[0x101ac000-0x10020000:0x101ad000-0x10020000])
for x in [0x10172e60]:
 u.mem_write(x,raw[x-0x10020000:x-0x10020000+4])
wake=[]
def service(u,addr,size,_):
 if addr==0x10172e60:
  wake.append(m.word(0xc1f94b84)&0xc0000000)
  u.reg_write(UC_ARM_REG_R0,0)
 elif addr==0x10172fb4:
  dst=u.reg_read(UC_ARM_REG_R0)
  src=u.reg_read(UC_ARM_REG_R1)
  n=u.reg_read(UC_ARM_REG_R2)
  assert dst==0xc1f94b84 and n==48
  u.mem_write(dst,bytes(u.mem_read(src,n)))
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for x in [0x10172e60]:u.hook_add(UC_HOOK_CODE,service,None,begin=x,end=x)
''' + src[src.index('u.hook_add(UC_HOOK_CODE,hook'):]
src=src.replace('def wait(m,n):','def wait(m,n):\n if m.waits[-1] in (25,50):m.word(0xc1817144,0)')
exec(src)
assert wake==keys==[0x80000000,0,0x80000000,0xc0000000,0],(wake,keys)
assert m.written[LOG]==(D/'LUTTEST.TXT').read_bytes()
assert len(pulses)==1 and m.waits.count(250)==0
(D/'replay.json').write_text(json.dumps(dict(fw=sha(raw),module=sha(app),service_events=wake,display=osd,jpeg_simulated=False,device_log_match=True,limitation='RTOS wake and GUI consumption are mocked, no physical shutter or JPEG backend.'),indent=2))
print('device log exact match; notifications', [hex(k) for k in wake])

