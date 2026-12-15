from pathlib import Path
import sys,struct,json,tempfile,shutil
from prepare import OG,WIDE,SMALL,fnv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sd-menu-xm'))
from build_xd import WZ
sys.path.insert(0,str(WZ))
from qemu_test import fat,CARD,Session,create_sd,rp,z50_input,sha
EG=D/'out/EG1630XN.BIN'
def first(p):
 with p.open('rb') as f:return f.read(2048)
def add_dirs(path,files):
 # A small FAT32 fixture with the unmodified leading sectors of the real movies.
 dirs={():{},('DCIM',):{},('DCIM','100NZ_50'):{},('Z50PLAY',):{}}
 for n,p in enumerate((OG,WIDE,SMALL),68):
  x=first(p)
  dirs['DCIM','100NZ_50'][f'DSC_{n:04}.MOV']=x
  if p!=SMALL:
   name=fnv(x[:1024]);dirs[('Z50PLAY',)][name]=first(D/'out/Z50PLAY'/name)
 with path.open('r+b') as f:
  f.seek(create_sd.START*512+36)
  nf=struct.unpack('<I',f.read(4))[0]*512
  start=(create_sd.START+create_sd.RESERVED)*512
  root=start+2*nf
  nxt=3+sum((len(x)+32767)//32768 for x in files.values())
  def alloc():
   nonlocal nxt
   k=nxt;nxt+=1
   for t in (start,start+nf):f.seek(t+4*k);f.write(struct.pack('<I',0xfffffff))
   return k
  def at(i):return root+(i-2)*32768
  def ent(name,k,n=0):
   tag=(Path(name).stem.ljust(8)+Path(name).suffix[1:].ljust(3)) if name not in ['.','..'] else name.ljust(11)
   return struct.pack('<11sB14xHI',tag.encode(),32 if n else 16,k,n)
  kl={():2}
  for parent,entries in dirs.items():
   if not parent:continue
   k=kl[parent]=alloc()
   f.seek(at(kl[parent[:-1]])+(len(files)+1 if len(parent)==1 else 2)*32+(32 if parent==('Z50PLAY',) else 0))
   f.write(ent(parent[-1],k))
   f.seek(at(k));f.write(ent('.',k)+ent('..',kl[parent[:-1]] if len(parent)>1 else 0))
   for j,(name,data) in enumerate(entries.items(),2):
    pos=alloc();f.seek(at(k)+32*j);f.write(ent(name,pos,len(data)))
    f.seek(at(pos));f.write(data)
def run():
 files={p.name:p.read_bytes() for p in CARD.iterdir() if p.is_file()}
 files.update({p.name:p.read_bytes() for p in (D.parent/'sd-menu-xm/out').glob('*') if p.suffix in ('.Z50','.LAB')})
 files['PLAYDBG.NKA']=(D.parent/'sd-menu-xm-play4/out/PLAYDBG.NKA').read_bytes()
 log=dict(sha256=sha(EG.read_bytes()),physical=False,scope='QEMU boot and direct calls to XM/XN functions on FAT32 header fixtures. Not playback on silicon.',tests=[])
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  local=d/EG.name;shutil.copyfile(EG,local)
  fat(d/'sd.img',files);add_dirs(d/'sd.img',files)
  s=Session('xd',firmware=local,sd_image=d/'sd.img',sd_writable=True,output=d/'logs',device_env=z50_input.shooting_env(selector='movie'))
  try:
   def call(a,*args):return rp.call_on(s,'02',a&~1,list(args),seconds=80)[0]
   s.run_to(0x100531bc,seconds=160)
   print('kernel started',flush=True)
   s.run_for(20)
   for i in range(28):
    st=z50_input.selector_state(s)
    if st['setting_158e']==1 and st['movie_switch'] and int.from_bytes(s.remote.memory(0xc201d9c8+0x42*12+4,4),'little'):break
    s.run_for(2)
   print(st,flush=True);log['selector']=st
   assert st['setting_158e']==1
   addr=call(rp.MALLOC,256,0);assert addr
   for i,x in enumerate((OG,WIDE,SMALL,None),68):
    source=f'A:\\DCIM\\100NZ_50\\DSC_{i:04}.MOV'
    rp.write(s,addr,source.encode().ljust(32,b'\0')+b'A:\\Z50PLAY\\00000000.MOV'.ljust(32,b'\0'))
    result=call(0x11e14868,addr,addr+32)
    got=s.remote.memory(addr+32,32).split(b'\0')[0].decode('ascii')
    log['tests'].append([source,result,got]);print(log['tests'][-1],flush=True)
   assert [row[1] for row in log['tests']]==[1,1,0,0]
   log['passed']=True
  finally:
   (D/'report/qemu.json').write_text(json.dumps(log,indent=2));s.close()
if __name__=='__main__':run()
