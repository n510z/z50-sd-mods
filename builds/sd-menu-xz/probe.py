from xx_lab import *
def photo(m):
 m.u.mem_map(0xed733000,0x100000)
 select_mode(m,0)
 m.on_wait=None
 up,stock,h=fixture(m)
 m.word(0xc180afc8,tmp+32)
 up(movie=0)
 assert m.parse()>0
 return up
if __name__=='__main__':
 up=photo(m)
 print(hex(symbols['sd_read_menu']),data(m),[hex(m.word(m.p+k)) for k in range(0,20,4)])
 s=m.word(state+4)
 for j in range(m.word(m.p)):
  addr=m.p+256+20*j
  a,b,op,v,own=struct.unpack('<5I',m.u.mem_read(addr,20))
  def st(p):return bytes(m.u.mem_read(p,26)).split(bytes(1))[0] if p>0x10000 else p
  print(j,st(a),st(b),op,v,own,end=' ')
  if op in (2,3,6):
   print(hex(m.call(0x11e1b289,s,addr,0,0)),data(m),list(m.written),hex(m.word(s+0x136c)))
  else:print()
