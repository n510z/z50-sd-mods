exec(Path('video_lab.py').read_text().replace('23*4,tmp+0x2200','23*4,0'))

for arg in ['OFF','SUNSET.Z3D','ARCTIC.Z3D','LOG10.NKC','LOG12.NKC','CINE.NKC','WARM.NKC','IRVIBES.Z3D']:
 m.word(tmp+256+23*4,0)
 p=rows[arg]
 assert not m.call(0x11e1aa75,s,p,1)
 t=m.word(s+0x134c)
 print(arg,hex(t),m.word(t+8),m.word(t+0x1024),hex(m.word(t+0x1334)),end=' ')
 assert not m.call(0x11e1b139,s,0)
 m.call(0x11e19b9d,s)
 print(hex(m.word(d+0x674+23*4)),hex(m.word(d+0x88c)),end=' ')
 b=capture()
 up(movie=1,reset=False)
 c=capture()
 print('fx',m.word(s+0x1350),'ack',m.word(s+0x136c),'diff',[i for i in range(len(b)) if b[i]!=c[i]],sha(b''.join(c))[:7],[sha(x)[:4] for x in c[:5]],hex(m.word(d+0x66c)))



