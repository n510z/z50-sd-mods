from test_menu import *
from test_live import setup,LCD
from test_library import menus,FRAME,VIDEO,REQ,firmware_word
def make(pc=1,config=True):
 m,_,_=setup()
 if not config:
  for path in list(m.files):
   if 'ZCLR' in path:del m.files[path]
 m.word(0xc24e9770,pc)
 m.word(0xc24e0c94,pc)
 m.word(0xc24e96fc,2)
 m.word(0xc24e9700,5)
 m.word(0xd0395ee4,0x5555d555)
 mount=menus(m)
 m.word(0xc182c574,3)
 m.word(0xc182c324,0x3500)
 m.word(0xc202a9d8,2)
 m.word(0xc18326f8,1)
 m.u.mem_write(0xc202ac4c+2,b'\x06\x00')
 return m,mount
def click(m):return m.call(firmware_word(0x11117238))
def data(m):
 a=m.word(state+4)
 if not a:return {}
 return dict(name=bytes(m.u.mem_read(a+2680,13)).split(b'\0')[0].decode(), slot=m.word(a+0x1024), direct=m.word(a+0x1338), epoch=m.word(a+0x133c),effect=m.word(a+0x1350),blocked=m.word(a+0x1354),generation=m.word(a+0x1358),attempt=m.word(a+0x135c))
if __name__=='__main__':
 log={'sha256':sha(raw),'cases':[]}
 for pc in [0,1,2]:
  m,mount=make(pc)
  first=click(m)
  m.word(REQ,0)
  d=dict(pc=pc,first=first,after_click=data(m),root=mount(VIDEO),frame=mount(FRAME),after_menu=data(m))
  print(d,flush=True)
  log['cases'].append(d)
 (HERE/'report'/(EG.stem+'-replay.json')).write_text(json.dumps(log,indent=2))
