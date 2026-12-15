import struct
from pathlib import Path
def fill(path,files,create_sd,create):
 info=create(path,4096,cluster_kib=32)
 fat1=(create_sd.START+create_sd.RESERVED)*512
 size=info['fat_sectors']*512
 root=fat1+size*2
 dirs={'':2}
 parents={}
 for key in sorted(files):
  parent=''
  for part in key.split('/')[:-1]:
   child=(parent+'/'+part).lstrip('/')
   if child not in dirs:dirs[child]=len(dirs)+2
   parents[child]=parent
   parent=child
 entries={key:[] for key in dirs}
 def ent(name,num,length=0,isdir=True):
  stem,_,ext=name.partition('.')
  if name in ['.','..']:stem=name;ext=''
  assert len(stem)<=8 and len(ext)<=3
  return struct.pack('<11sB8xH4xHI',(stem.ljust(8)+ext.ljust(3)).encode(),16 if isdir else 32,num>>16,num&65535,length)
 with path.open('r+b') as f:
  def link(n,value):
   for off in (fat1,fat1+size):f.seek(off+4*n);f.write(struct.pack('<I',value))
  for k,parent in parents.items():
   entries[parent].append(ent(k.split('/')[-1],dirs[k]))
   entries[k]+=[ent('.',dirs[k]),ent('..',dirs[parent] if parent else 0)]
   link(dirs[k],0xfffffff)
  cluster=len(dirs)+2
  for k,b in sorted(files.items()):
   if k.endswith('/'):continue
   parent,_,name=k.rpartition('/')
   entries[parent].append(ent(name,cluster,len(b),False))
   assert b
   for j in range(0,len(b),32768):
    link(cluster,cluster+1 if j+32768<len(b) else 0xfffffff)
    f.seek(root+(cluster-2)*32768);f.write(b[j:j+32768]);cluster+=1
  for k,a in entries.items():
   assert len(a)<1000
   f.seek(root+(dirs[k]-2)*32768+(0 if k else 32))
   f.write(b''.join(a)+bytes(32))
  for n in [1,7]:
   f.seek((create_sd.START+n)*512+488)
   f.write(struct.pack('<II',info['clusters']-cluster+2,cluster))
 return info
