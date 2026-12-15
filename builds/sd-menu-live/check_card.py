"""Check a copy of the card with the compiled ARM parser. Never run a supplied app."""
from pathlib import Path
import argparse
import binascii
import struct
from build import CARD, gcc
from test_menu import Lab, config


def check(folder):
    m=Lab()
    m.files={config:(folder/'Z50MENU.TXT').read_bytes()}
    count=m.parse()
    if not 0<count<=128:
        raise ValueError('Invalid Z50MENU.TXT, ARM status %d' % (count-2**32))
    for i in range(count):
        label,arg,op,value=struct.unpack('<4I',m.u.mem_read(m.p+160+i*16,16))
        name=bytes(m.u.mem_read(arg,14)).split(b'\0')[0].decode('ascii')
        title=bytes(m.u.mem_read(label,26)).split(b'\0')[0].decode('ascii')
        print('%3d  %-25s %s' % (i+1,title,name))
        if op in (2,3) and name!='OFF':
            m.files['A:\\'+name]=(folder/name).read_bytes()
            if m.choose(i)!=0:
                raise ValueError('Invalid tone table '+name)
        elif op==6 and name!='OFF':
            # A fixture uses a bump allocator. Isolate each full cube to
            # avoid summing all earlier high-water marks on a large menu.
            c=Lab()
            c.files={config:m.files[config],'A:\\'+name:(folder/name).read_bytes()}
            assert c.parse()==count
            if c.choose(i)!=0: raise ValueError('Invalid 3D LUT '+name)
        elif op==5:
            # Data checks only. A valid CRC is not proof of authorship or safety.
            data=(folder/name).read_bytes()
            magic,head,api,size,bss,entry,offset,n,_,_,crc,_=struct.unpack_from(gcc.HEADER,data)
            if (magic!=gcc.MAGIC or api!=1 or head!=struct.calcsize(gcc.HEADER) or len(data)!=head+size
                or not entry&1 or entry>=offset or offset+4*n!=size or offset%4
                or binascii.crc_hqx(data[head:],0)!=crc):
                raise ValueError('Invalid NKA1 layout/CRC '+name)
            reloc=struct.unpack_from('<%dI'%n,data,head+offset)
            if any(k%4 or k>=offset for k in reloc) or len(set(reloc))!=n:
                raise ValueError('Invalid NKA1 relocations '+name)
    print('OK:',count,'rows. No application executed.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?',type=Path,default=CARD)
    check(parser.parse_args().folder)
