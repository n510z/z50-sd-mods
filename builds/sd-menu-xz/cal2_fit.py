import re,os,json,hashlib,shutil,binascii,struct,csv
from pathlib import Path
from cal2_data import *
# Reuse the first-pass fitting functions, without regenerating its profiles.
exec(Path('cal_fit.py').read_text(encoding='utf-8-sig').split('result=[]')[0])
from cal2_data import p,v,W,target,names,K1,mae
dest=W/'card/MODS'
out=dest/'LUTS'
for d in [out,dest/'MENU',dest/'APPS']:d.mkdir(parents=True,exist_ok=True)
orig=W/'original'
orig.mkdir(exist_ok=True)
for f in ['MOD02.Z50','MOD10.Z50','MOD03.Z50','MOD07.Z50']:
 q=orig/f
 if not q.exists():shutil.copyfile(Path('E:/MODS/MENU')/f,q)
for f in ['ZCLRA.CFG','ZCLRB.CFG']:
 if not (orig/f).exists():shutil.copyfile(Path('E:/MODS/CONFIG')/f,orig/f)
assert np.all(n['iso']==140)
assert 'DONE 18' in (W/'LUT00002.TXT').read_text() and 'STEP SEA GLASS' in (W/'VID00003.TXT').read_text()
assert [int(x) for x in re.findall(r'DSC_(\d+).JPG +(?:OFF|CP\d\d.Z3D) ',(W/'LUT00002.TXT').read_text())]==list(range(151,169))
clean=[2,3,5,6,7,8,10]
def prof(i,mode):return decode((K1/('C%s%02d.D4P'%(mode,i))).read_bytes())
def change(i,mode,base,idx):
 ob=p if mode=='P' else v
 x=ob[0]
 err=ob[i]-target(i,x)
 pr=prof(i,mode)
 J=response(x,pr,mode)
 cor,test=fitcurve(x,pr,mode,err,i,idx)
 cor,test=hueadjust(x,cor,test,i,idx)
 def loss(r):return mae(r)+.24*mae(r[:16])+.20*mae(r[128:135])
 # Keep corrections broad and damped. A signed derivative at a clip is unreliable.
 return cor,err,test,loss(err),loss(test)
def blend(a,b,frac):
 m,c,h,g=a;z,k,j,l=b
 return quantize(m*(1-frac)+z*frac,(1-frac)*c+frac*k,np.rint(h*(1-frac)+frac*j).astype(int),g*(1-frac)+l*frac)
def calc(i,mode):
 old=prof(i,mode)
 full=np.ones(144,bool)
 pr,err,test,x,y=change(i,mode,old,full)
 val=[]
 for fold in range(4):
  tr=np.arange(144)%4!=fold
  _,e,pred,_,_=change(i,mode,old,tr)
  val.append([mae(e[~tr]),mae(pred[~tr])])
 a,b=np.mean(val,axis=0)
 wt=.58 if b<a*.95 else .30 if b<a*.99 else 0
 if i in (7,12,13):wt=min(.48,wt)
 return blend(old,pr,wt),[float(a),float(b),wt]
table=[]
for i in range(1,18):
 name='ZC%02d'%i
 z=(K1/('CP%02d.Z3D'%i)).read_bytes()
 assert z==(K1/('CV%02d.Z3D'%i)).read_bytes()
 pc,pcv=calc(i,'P')
 if i in clean:vc,vcv=calc(i,'V')
 else:vc,vcv=prof(i,'V'),None
 # Only use new interval measurements with a distinctive response and valid log.
 # If not available, use the measured photo transform with a small contribution
 # from the original video model. Never learn from a held previous profile.
 joint=blend(pc,vc,.47 if vcv else .10)
 b=encode(z[-4:],joint)
 assert len(b)==816 and np.all(np.diff(decode(b)[1],axis=1)>=0)
 (out/(name+'.D4P')).write_bytes(b);(out/(name+'.Z3D')).write_bytes(z)
 r=dict(i=i,name=names[i],stem=name,old=mae(P[i]-target(i,P[0])) if i in ids else None,photo=mae(p[i]-target(i,p[0])),video=mae(v[i]-target(i,v[0])) if vcv else None,pcv=pcv,vcv=vcv)
 table.append(r)
 print(name,names[i],np.round(pcv,2),np.round(vcv,2) if vcv else 'photo + model')
def mod(k,items):
 lines=(orig/k).read_text().splitlines()
 lines=[line for line in lines if line.split('|')[0] not in ('cube','log','lut')]
 for j in items:lines.append('cube|ZC%02d.Z3D|%s'%(j,names[j]) if j else 'cube|OFF|DISABLE 3D LUT')
 (dest/'MENU'/k).write_bytes(('\r\n'.join(lines)+'\r\n').encode('ascii'))
mod('MOD02.Z50',[1,2,0,*range(3,11)])
mod('MOD10.Z50',range(11,18))
(W/'results.json').write_text(json.dumps(table,indent=1))
print('means',np.mean([r['old'] for r in table if r['old']]),np.mean([r['photo'] for r in table if r['old']]))

