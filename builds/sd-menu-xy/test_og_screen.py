from screen_og import *
import json
rows=list(mount(FRAME))
audit=[]
for i,row in enumerate(rows):
 n=len(m.sets)
 capture(SETUP,'SD ADD-ONS','right',*(['down']*i),'ok')
 s=m.word(0xd0395ef4)
 assert m.word(s+0x168c)==[3,2][i] and m.sets[n:]==[(1,4 if i==1 else 5,0)]
 audit.append(dict(label=row,request=m.sets[n:],target=m.word(s+0x168c)))
assert list(mount(FRAME))==rows
(D/'report'/('two-'+build.EG.stem+'.json')).write_text(json.dumps(dict(sha=sha(raw),rows=rows,steps=audit),indent=2))
print('OK',audit)
