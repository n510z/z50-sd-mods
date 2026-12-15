"""Encode 16x16 monochrome tab artwork as a line in MODnn.Z50."""
from pathlib import Path
import sys

# Original pixel symbols. Top to bottom, MSB on the left.
art=[
'0000 0180 1998 1FF8 0FF0 3FFC 7DBE 799E 799E 7DBE 3FFC 0FF0 1FF8 1998 0180 0000',
'0000 0000 0000 7FE0 7FE6 7FEE 7FFE 7FFE 7FFE 7FFE 7FEE 7FE6 7FE0 0000 0000 0000',
'0000 0000 0180 07E0 1818 6006 581A 4662 4182 4182 4182 318C 0C30 03C0 0000 0000',
'0000 0000 3E7C 3E7C 3E7C 3E7C 3E7C 0000 0000 3E7C 3E7C 3E7C 3E7C 3E7C 0000 0000',
'0000 0000 0000 1FF8 3FFC 77EE 77FE 41DA 77FE 77BE 3FFC 3C3C 381C 1008 0000 0000',
'0000 0000 07E0 1FF8 399C 399C 7FFE 67E6 67E6 7FFE 3FF8 3F00 1F80 0780 0000 0000',
'0000 0000 1FF8 2004 4FF2 4FF2 4FF2 4002 4992 5D86 499A 4002 2004 1FF8 0000 0000',
'0000 0000 07E0 0FF0 7FFE 7C3E 799E 73CE 73CE 799E 7C3E 7FFE 7FFE 0000 0000 0000',
'0000 0000 0000 0180 03C0 07E0 0FF0 1FF8 3FFC 0FF0 0FF0 0FF0 0FF0 0FF0 0000 0000',
'0000 0000 7FFE 4422 4422 7FFE 4422 4422 4422 4422 7FFE 4422 4422 7FFE 0000 0000'
]
def line(icon):
    if len(icon)!=64 or not int(icon,16): raise ValueError('expected non-empty 16x16 artwork')
    return 'icon|'+icon.upper()+'|TAB'
if __name__=='__main__':
    if sys.argv[1:]==['--defaults']:
        for path in (Path(__file__).parent/'card').glob('MOD*.Z50'):
            i=int(path.stem[-2:])
            lines=path.read_text('ascii').splitlines()
            if i<len(art) and not any(x.startswith('icon|') for x in lines):
                lines.insert(1,line(art[i].replace(' ','')))
                path.write_bytes(('\n'.join(lines)+'\n').encode('ascii'))
    else:
        from PIL import Image
        im=Image.open(sys.argv[1]).convert('RGBA')
        if im.size!=(16,16):raise ValueError('expected 16x16 PNG (white on black or transparent)')
        mask=''.join('1' if a>=128 and r+g+b>=384 else '0' for r,g,b,a in im.getdata())
        print(line(f'{int(mask,2):064X}'))

