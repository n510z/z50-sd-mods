import struct
BASE=0x10020000
st=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
xd=open(r'Z:\proshivka\open+lut\sd-menu-xd\out\EG1630XD.BIN','rb').read()
def recs(b):
    out=[]
    # 6-word records aligned so that word[4] is base (see 0x1136a94c record)
    start=0x1136a94c
    while start>0x1136a000: start-=24
    a=start
    while a<0x1136b100:
        w=struct.unpack_from('<6I',b,a-BASE)
        if 0x80000000<=w[4]<0xff000000 and w[1]:
            out.append((a,w))
        a+=24
    return out
for name,b in (('stock',st),('XD',xd)):
    print(name)
    for a,w in sorted(recs(b),key=lambda t:t[1][4]):
        if 0xa0000000<=w[4]<0xc0000000 or 0x88000000<=w[4]<0x90000000:
            print(' ',hex(a),'base',hex(w[4]),'end',hex(w[4]+w[1]),'total',hex(w[1]),'w2',hex(w[2]),'id?',hex(w[3]),'w0',hex(w[0]),'w5',hex(w[5]))
