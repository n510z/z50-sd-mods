"""XM control and full-resolution LCD reader. No REC or firmware changes."""
import argparse,struct,json,time,datetime
from pathlib import Path
import numpy as np
from PIL import Image
from monitor import video
D=Path(__file__).resolve().parent
XM=0x31544d58
KEYS=('down','up','left','right','ok','play','menu','i')
SIZE=0x4500
def request(cam,cmd,index=0):
 raw,(rc,p)=cam.read(0x94ff,(0xfeeb,0x314b5850,cmd,index,XM))
 if rc!=0x2001 or not p or p[0]!=0x2001:
  raise RuntimeError(f'XM disabled, busy or unavailable ({rc:#x}, {p})')
 if len(raw)!=SIZE:raise ValueError('Short packet')
 h=struct.unpack_from('<11I',raw)
 if h[0]!=XM or h[2:4]!=(cmd,SIZE) or tuple(p)!=(0x2001,SIZE,h[1],cmd,XM):raise ValueError('Invalid XM packet')
 return h,raw
def explain(events):
 starts=[i for i,e in enumerate(events) if e['stage']=='prohibit']
 if not starts:return 'Нет начала USB REC в сохранённом фрагменте. Для аппаратной кнопки смотреть этапы кодера.'
 seq=events[starts[-1]:]
 by={e['stage']:e for e in seq}
 if seq[0]['value']:return f"Запрет в момент проверки Nikon, D0A4 = {seq[0]['value']:#x}"
 if 'start_result' not in by:return 'Неполный след. Нет результата запроса старта.'
 rc=by['start_result']['value']
 if not rc:return 'Внутренний старт принят. Проверить последующие события, очередь и файл.'
 if 'rec_busy' not in by:return 'Нет замера занятости, возможен пропуск события.'
 if by['rec_busy']['value']:return 'Служба была занята при проверке готовности.'
 if 'submit_result' not in by:
  return 'Нет отправки заявки. Проверить состояние готовности службы, ожидается 2. Возможен пропуск события.'
 if by['submit_result']['value']:return 'Отказ при отправке заявки. Проверить подтверждение 0x10 и статус службы.'
 if 'wait_result' not in by:return 'Нет результата ожидания после отправки.'
 if not by['wait_result']['value']:return 'Не получено успешное подтверждение события 0x40000.'
 if by['wait_result']['completion']==30:return 'Подтверждение есть, значение завершения подготовки 0x1E.'
 return f'Код {rc:#x}, недостаточно данных для определения причины.'
def journal(cam):
 h,data=request(cam,2)
 return decode_log(data)
def decode_log(data):
 h=struct.unpack_from('<11I',data)
 if len(data) not in (2176,SIZE) or h[0]!=XM or h[2]!=2 or h[3]!=len(data):raise ValueError('Invalid XM journal')
 names=json.loads((D/'out/EG1630XM.json').read_bytes())['events']
 result=[]
 for n in range(max(1,h[1]-31),h[1]+1):
  r=struct.unpack_from('<16I',data,128+64*((n-1)%32))
  if r[0]!=n:raise ValueError('Inconsistent journal sequence')
  result.append(dict(n=n,stage=names[str(r[1])]['name'],value=r[2],rec=r[3],result=r[4],error=r[5],pending=r[6],depth=r[7],avc=list(r[8:10]),mode=(r[10]>>16)&255,busy=(r[11]>>8)&255,completion=(r[11]>>16)&255,layout=hex(r[12]),active=hex(r[13]),guard=hex(r[14]),marker=r[15]))
 return dict(summary=explain(result),events=result,total=h[1],marker=h[9],player_samples=h[10])
def capture(cam,overlay=True):
 start=time.monotonic()
 planes=[];headers=[]
 for plane,count in enumerate([20,10,40,20] if overlay else [20,10]):
  pixels=bytearray()
  for k in range(count):
   h,raw=request(cam,3+plane,k)
   if h[4:6]!=(plane,k):raise ValueError('Wrong LCD tile')
   headers.append(h);pixels+=raw[128:17408]
  planes.append(bytes(pixels))
 img=video(planes[0]+planes[1],0,720,480,True)
 if overlay:
  a=np.frombuffer(planes[2],np.uint8).reshape(480,360,4)
  y=a[:,:,:2].reshape(480,720)
  uv=a[:,:,2:].repeat(2,axis=1)
  layer=Image.frombytes('YCbCr',(720,480),np.dstack([y,uv]).tobytes()).convert('RGB')
  img.paste(layer,(0,0),Image.frombytes('L',(720,480),planes[3]))
 return img,planes,dict(tiles=len(headers),banks=[h[6] for h in headers[:30]],formats=sorted(set(h[8] for h in headers)),seconds=round(time.monotonic()-start,4))
def main():
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['log','lcd','mark','tap',*KEYS])
 p.add_argument('values',type=int,nargs='*')
 p.add_argument('--video-only',action='store_true')
 p.add_argument('--frames',type=int,default=1,choices=range(1,61),metavar='1..60')
 args=p.parse_args()
 action=args.action
 v=args.values
 if len(v)!={'tap':2,'mark':1}.get(action,0) or (action!='lcd' and args.frames!=1):p.error('Check arguments')
 if action=='tap' and not (0<=v[0]<720 and 0<=v[1]<480):p.error('Outside LCD')
 if action=='mark' and not 0<=v[0]<2**32:p.error('Expected uint32 marker')
 from log_xl import camera,lc,read
 folder=D/'report'/datetime.datetime.now().strftime('usb-%Y%m%d-%H%M%S-%f')
 folder.mkdir()
 print(folder,flush=True)
 with camera() as cam:
  info=cam.device_info()
  if info['model'].strip()!='Z 50' or info['version']!='V2.60':raise RuntimeError('Expected Z 50 C2.60')
  c=lc.Cam(cam)
  def idle():
   b=c.prop(0x5001)
   if b is None or b<30 or c.prop(0xd1a6)!=1 or read(cam,10)[0]:raise RuntimeError('Need battery >=30% and idle movie mode')
  idle()
  before=journal(cam)
  (folder/'before.json').write_text(json.dumps(before,indent=2))
  if action=='lcd':
   for i in range(args.frames):
    idle()
    img,planes,meta=capture(cam,not args.video_only)
    img.save(folder/f'lcd-{i:04}.png')
    (folder/f'lcd-{i:04}.json').write_text(json.dumps(meta))
    print(i,meta,flush=True)
  elif action!='log':
   if action=='mark':cmd,idx=8,v[0]
   elif action=='tap':cmd,idx=9,v[0]+(v[1]<<16)
   else:cmd,idx=7,KEYS.index(action)
   h,_=request(cam,cmd,idx)
   if cmd in (7,9) and h[4]!=3:raise RuntimeError('Input busy or pulse unconfirmed')
   if cmd==8 and h[9]!=idx:raise RuntimeError('RAM marker not updated')
   print('Sent',action,idx)
  after=journal(cam)
  (folder/'log.json').write_text(json.dumps(after,indent=2))
  print(after["summary"])
if __name__=='__main__':main()
