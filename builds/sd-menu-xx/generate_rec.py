from pathlib import Path
d=Path(__file__).resolve().parent
orig=(d/'qemu_xx.py').read_text()
s=(d.parent/'sd-menu-xv/qemu_v.py').read_text()
chunk=s[s.index("                log['scope']"):s.index("            if case=='bare'")]
chunk=chunk.replace('[1,1,0,2,1]','[1,1,0,2,3,1]').replace('[3,2,5][i]','[3,2,5,6][i]').replace('if i==2 else','if i>=2 else')
chunk='                p=read(0xd0395ef4)\n'+chunk
s=orig.replace("            if case=='bare'",chunk+"            if case=='bare'").replace("('qemu-'+case","('recording-'+case")
s=s.replace("    files['MODS/LOGS/']", """    files['EG1630XX.BIN']=EG.read_bytes()
    files['DCIM/']=b''
    files['NIKON/']=b''
    files['MODS/LOGS/']""")
(d/'qemu_record.py').write_text(s)
