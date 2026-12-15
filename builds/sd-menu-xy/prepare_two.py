from menu_two import *
prepare()
p=D/'build_xy.py'
s=p.read_text()
assert 'for n in (' in s
s=s[:s.index('for n in (')]+"""shutil.copytree(XX/'kit',D/'kit',dirs_exist_ok=True)
from menu_two import prepare
prepare()
"""
p.write_text(s)
p=D/'qemu_xx.py'
s=p.read_text().replace("build.HERE=HERE","if '--xx' in sys.argv:build.EG=D.parent/'sd-menu-xx/out/EG1630XX.BIN'\nbuild.HERE=HERE").replace("len(log['frame'])==4 and '16x9 4096x2304 25p' in log['frame']","log['frame']==['OG 3840x2560 25p','OG 3216x2160 30p']").replace("('qemu-'+case","('two-'+EG.stem+'-'+case")
p.write_text(s)
p=D/'xx_lab.py'
s=p.read_text().replace('build.HERE=D',"""if '--xx' in sys.argv:
 build.EG=build.SOURCE=D.parent/'sd-menu-xx/out/EG1630XX.BIN'
 build.EXPECTED='fe97a93241487dc2e870b0e989714313b0f2547f15a54aff180fad95647f7e3d'
build.HERE=D""")
p.write_text(s)
p=D/'screen_og.py'
s=p.read_text().split("if '--legacy'")[0]+"""prefix='@two-'+build.EG.stem
capture(VIDEO,'VIDEO PROFILES',prefix,'down',prefix+'-30','menu')
assert list(mount(FRAME))==['OG 3840x2560 25p','OG 3216x2160 30p']
for k in (prefix,prefix+'-30'):
 lines=m.shots[k]
 assert '3840X2560' in lines[3] and '3216X2160' in lines[4] and not ''.join(lines[5:12]).strip()
 assert '4096' not in str(lines)
"""
p.write_text(s)
p=D/'test_og_screen.py'
p.write_text("""from screen_og import *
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
""")
p=D/'test_switch_w.py'
s=p.read_text()
s='# Two recording profiles, test every transition at each quality.\n'+s[s.index('from rig import'):].replace("assert [x[0] for x in menu][-2:]==['OG 4096x2304 TAG','16x9 4096x2304 25p']","assert [x[0] for x in menu]==['OG 3840x2560 25p','OG 3216x2160 30p']").replace('pick((i+1)%4','pick((i+1)%2')
s=s[:s.index(' seq=[1,0,2,3')]+""" seq=[1,0,0,1,1]
 assert len(set(zip(seq,seq[1:])))==4
 for q in [1,0,2]:
  for i in seq[1:]:cycle(i,q)
 record(1)
 cycle(0)
"""+s[s.index(' # Ordinary profile'):]
s=s.replace("'switch.json'","'two-switch.json'")
p.write_text(s)
