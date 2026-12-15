"""XL playback monitor. Local offline preview unless --camera is explicitly supplied.
One persistent WPD session. No changes to settings, memory, REC, or files on camera.
"""
from pathlib import Path
import struct,time,json,argparse,datetime,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
MAGIC=0x314b5850
LEN=0x4500
def video(raw,start,w,h,has_uv):
 y=np.frombuffer(raw,np.uint8,w*h,start).reshape(h,w)
 if not has_uv:return Image.fromarray(y).convert('RGB')
 uv=np.frombuffer(raw,np.uint8,w*h//2,start+w*h).reshape(h//2,w//2,2).repeat(2,0).repeat(2,1)
 return Image.frombytes('YCbCr',(w,h),np.dstack([y,uv]).tobytes()).convert('RGB')
def decode(raw,live):
 if len(raw)!=LEN:raise ValueError('Incomplete image')
 h=struct.unpack_from('<64I',raw)
 magic,seq,flags,n=h[:4]
 if magic!=MAGIC or n!=LEN or h[35]!=int(live) or flags&~(14 if live else 7):raise ValueError('Wrong image header')
 src=video(raw,256,96,64,True) if flags&1 else None
 lcd=video(raw,9472,90,60,flags&4) if flags&2 else None
 if flags&8:
  # Same separate Y and alpha overlay as the WL console, in reduced resolution.
  layer=Image.frombytes('L',(80,56),raw[256:4736]).resize((90,60),Image.Resampling.NEAREST)
  mask=Image.frombytes('L',(80,56),raw[4736:9216]).resize((90,60),Image.Resampling.NEAREST)
  if lcd is None:lcd=Image.new('RGB',(90,60))
  lcd.paste(layer,(0,0),mask)
 return dict(seq=seq,flags=flags,live=live,source=list(h[4:8]),dest=list(h[8:12]),size=list(h[16:18]),pool=list(h[18:24]),lcd=list(h[24:32]),header=h[:40],sha256=hashlib.sha256(raw).hexdigest()),src,lcd
class Busy(Exception):pass
def receive(cam,kind):
 data,(code,p)=cam.read(0x94ff,(0xfeeb,MAGIC,kind,0,0))
 if code!=0x2001 or not p:raise RuntimeError('No XL PTP data: '+hex(code))
 if p[0]==0xa001:raise Busy('OFF or busy')
 if p[0]!=0x2001:raise RuntimeError('Monitor off or busy: '+hex(p[0]))
 if len(p)!=5 or p[1]!=len(data) or p[4]!=MAGIC:raise ValueError('Short PTP response')
 status,a,b=decode(data,kind)
 if list(p[2:4])!=[status['seq'],status['flags']]:raise ValueError('Frame changed during transfer')
 return data,status,a,b
def font(sz,bold=False):
 try:return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib' if bold else 'segoeui')+'.ttf',sz)
 except OSError:return ImageFont.load_default()
def dashboard(sample,live=None,caption='Эмулятор   /   DSC_0061.MOV   /   25p'):
 st,src,lcd=sample
 canvas=Image.new('RGB',(1020,390),'#101821')
 dr=ImageDraw.Draw(canvas)
 def label(x,y,s,n=16,col='#bed0df',bold=False):dr.text((x,y),s,font=font(n,bold),fill=col)
 label(18,10,'Z 50    /    PLAY DEBUG',19,'#73e3c8',True)
 label(356,12,caption)
 for j,(text,im) in enumerate([('Перед масштабированием',src),('Видеослой LCD',lcd),('Текущий экран USB',live[2] if live else None)]):
  x=18+334*j
  label(x,60,text,18,'#f2f6fa',True)
  dr.rectangle((x,96,x+311,303),fill='#060b0f')
  if im:canvas.paste(im.resize((312,208),Image.Resampling.NEAREST),(x,96))
  else:label(x+16,180,'Нет кадра')
 label(18,324,'Кадр плеера  '+str(st['seq'])+'     /     '+str(st['size'][0])+' × '+str(st['size'][1])+'     /     слот  '+str(st['pool'][5]),17,'#f2f6fa')
 label(18,355,'Y  %08X      UV  %08X      шаг буфера  %08X      LCD  %d × %d      шаг строки  %d' % (st['source'][0],st['source'][1],st['pool'][3],st['lcd'][2]&65535,st['lcd'][2]>>16,st['lcd'][6]))
 return canvas
def monitor(cam,folder,seconds,show):
 from log_xl import read,lc
 c=lc.Cam(cam)
 info=cam.device_info()
 if info['model'].strip()!='Z 50' or info['version']!='V2.60':raise RuntimeError('Need Nikon Z 50 C2.60')
 start=time.monotonic();next_bat=0;last=-1;recent=None;count=0;errors=0;started=False
 with (folder/'events.jsonl').open('x',encoding='utf8') as log:
  while time.monotonic()-start<seconds:
   now=time.monotonic()-start
   if now>=next_bat:
    bat=c.prop(0x5001);next_bat=now+3
    if bat is None or bat<30:raise RuntimeError('Charge battery')
   try:
    rec,err,pending,depth=read(cam,10)
   except RuntimeError as exc:
    # XL only publishes recording counters in movie mode. Other modes
    # still answer the basic status request, including during a transition.
    if '40961' not in str(exc):raise
    mode=read(cam,0)[2]
    print(json.dumps(dict(t=round(now,4),battery=bat,mode=mode,status='waiting for movie mode')),file=log,flush=True)
    if show:
     blank=dict(seq=0,size=[0,0],pool=[0]*6,lcd=[0]*8,source=[0]*4)
     if not show(dashboard(recent or (blank,None,None),None,'USB    /    режим %d    /    ждём возврата в видео'%mode)):break
    time.sleep(.3)
    continue
   row=dict(t=round(now,4),battery=bat,rec=rec,error=err,pending=pending,depth=depth)
   if not rec and not err:
    try:
     raw,st,a,b=receive(cam,1)
     live=(st,a,b)
     row['live']=st
     (folder/'live.pkt').write_bytes(raw)
     if st['seq'] and st['seq']!=last:
      raw,ps,x,y=receive(cam,0)
      if ps['seq']!=last:
       last=ps['seq'];recent=(ps,x,y);count+=1
       (folder/f'play-{last:08}.pkt').write_bytes(raw)
       row['play']=ps
     if show:
      im=dashboard(recent or (st,None,None),live,'USB    /    %.1f с    /    %d %%    /    %s'%(now,bat,'новый кадр' if 'play' in row else 'последний кадр'))
      if not show(im):break
     errors=0;started=True
    except Busy:
     row['status']='OFF or busy'
     errors+=1
     if errors==3:print('PLAY DEBUG > USB MONITOR > OK (ON)',flush=True)
     if started and errors>12:break
     time.sleep(.2)
   elif show:
    blank=dict(seq=0,size=[0,0],pool=[0]*6,lcd=[0]*8,source=[0]*4)
    if not show(dashboard(recent or (blank,None,None),None,'REC  %d   /   очередь  %d   /   %d %%' % (rec,depth,bat))):break
   print(json.dumps(row),file=log,flush=True)
   time.sleep(.12 if rec else .06)
 return count
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--camera',action='store_true')
 ap.add_argument('--seconds',type=int,choices=range(1,3601),metavar='1..3600',default=180)
 ap.add_argument('--headless',action='store_true')
 args=ap.parse_args()
 if not args.camera:
  for i in (1,4,8,12):
   frame,live=[decode((D/'report'/f'{k}-{i:02}.pkt').read_bytes(),k=='live') for k in ('frame','live')]
   dashboard(frame,live).save(D/'report'/f'preview-{i:02}.png')
  print('Offline preview in report');return
 from log_xl import camera
 folder=D/'report'/datetime.datetime.now().strftime('monitor-%Y%m%d-%H%M%S')
 folder.mkdir()
 show=None
 if not args.headless:
  import tkinter as tk
  from PIL import ImageTk
  win=tk.Tk();win.title('Z 50   /   PLAY DEBUG    •    XL')
  view=tk.Label(win);view.pack()
  def show(im):
   try:
    view.image=ImageTk.PhotoImage(im)
    view.configure(image=view.image)
    win.update();return True
   except tk.TclError:return False
 print(folder,flush=True)
 with camera() as cam:print('Received',monitor(cam,folder,args.seconds,show))
if __name__=='__main__':main()
