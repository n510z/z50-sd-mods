from screen_og import *
import json
rows=list(mount(FRAME))
assert len(rows)==4
def tick(m,n):
 if not m.events:
  print("extra",m.waits[-6:],[m.text(k) for k in (1,3,13,14)],m.sets)
  if len(m.waits)<300:m.events.extend(['','menu',''])
 m.script(m,n)
m.on_wait=tick
capture(SETUP,'SD ADD-ONS','down','ok','menu')
print('disabled',mount(VIDEO),mount(FRAME))
assert 'VIDEO PROFILES' not in mount(VIDEO) and not mount(FRAME)
capture(SETUP,'SD ADD-ONS','down','ok','menu')
assert 'VIDEO PROFILES' in mount(VIDEO) and list(mount(FRAME))==rows
print('enabled again')
audit=[]
for i,row in enumerate(rows):
 # Each opening starts with the first item. Confirm the row through the program's OK handler.
 n=len(m.sets)
 capture(SETUP,'SD ADD-ONS','right',*(['down']*i),'@verify'+str(i),'ok')
 s=m.word(0xd0395ef4)
 print('pick',i,m.sets[n:],m.word(s+0x168c),flush=True)
 assert m.word(s+0x168c)==[3,2,5,6][i]
 assert m.sets[n:]==[(1,4 if i==1 else 5,0)]
 audit.append(dict(label=row,request=m.sets[n:],target=m.word(s+0x168c)))
(D/'report/xx-pick.json').write_text(json.dumps(dict(sha=sha(raw),sd=card_readback,toggle_verified=True,steps=audit,recorded=False),indent=2))

