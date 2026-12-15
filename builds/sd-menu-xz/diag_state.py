from probe import *
for p in (sd/'MODS/CONFIG').glob('*.CFG'):m.files['A:'+chr(92)+str(p.relative_to(sd))]=p.read_bytes()
up=photo(m)
print('after parse',data(m))
up(movie=0)
s=m.word(state+4)
print('after ISP',data(m),[hex(m.word(s+v)) for v in [0x1024,0x1350,0x1354,0x136c]])
print('rows',m.word(m.p))
for j in [13,11,12,14,15,16,17,18,52]:
 addr=m.p+256+20*j
 print(j,hex(m.call(0x11e1b289,s,addr,0,0)),data(m),hex(m.word(s+0x136c)))
print('written',list(m.written))
for j in [32,33]:
 addr=m.p+256+20*j
 print(j,struct.unpack('<5I',m.u.mem_read(addr,20)))
 print('view change',hex(m.call(0x11e149c5,addr)),data(m),[hex(m.word(s+k)) for k in [0xa74,0xa8c,0xa90,0x1350,0x136c]])

