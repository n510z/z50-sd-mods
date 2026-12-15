"""XM desktop. One WPD owner, one operation at a time, no automatic retries."""
import argparse,datetime,threading,queue,json,tkinter as tk
from tkinter import ttk
from PIL import ImageTk,Image
from xm import D,request,capture,journal,KEYS
def work(cmds,events):
 try:
  from log_xl import camera,lc,read
  folder=D/'report'/datetime.datetime.now().strftime('console-%Y%m%d-%H%M%S-%f')
  folder.mkdir()
  with camera() as cam:
   info=cam.device_info()
   if info['model'].strip()!='Z 50' or info['version']!='V2.60':raise RuntimeError('Expected Z 50 C2.60')
   c=lc.Cam(cam)
   count=0
   while True:
    action,args=cmds.get()
    if action=='close':break
    charge=c.prop(0x5001)
    if charge is None or charge<30 or c.prop(0xd1a6)!=1:raise RuntimeError('Нужен видеорежим и заряд от 30 %')
    if read(cam,10)[0]:raise RuntimeError('Идёт запись. Опрос остановлен.')
    log=journal(cam)
    if action in KEYS or action=='tap':
     cmd,index=(9,args[0]+(args[1]<<16)) if action=='tap' else (7,KEYS.index(action))
     if request(cam,cmd,index)[0][4]!=3:raise RuntimeError('Камера не подтвердила ввод')
    if action=='log':
     path=folder/f'events-{count:05}.json'
     path.write_text(json.dumps(log,indent=2))
     events.put(('status',log['summary']+'   '+path.name))
    else:
     img,_,meta=capture(cam,args[-1])
     img.save(folder/'last.png')
     events.put(('image',(img,f"{charge} %     {meta['seconds']:.2f} с     PLAY {log['player_samples']}     REC LOG {log['total']}")))
    count+=1
 except Exception as e:events.put(('error',str(e)))
def main(demo=False):
 root=tk.Tk();root.title('Nikon Z 50   /   XM   /   720 × 480')
 root.resizable(False,False)
 status=tk.StringVar(value='Демонстрация из эмулятора' if demo else 'Подключение…')
 osd=tk.BooleanVar(value=True);touch=tk.BooleanVar(value=False);auto=tk.BooleanVar(value=False)
 cmds=queue.Queue();events=queue.Queue()
 canvas=tk.Canvas(root,width=720,height=480,highlightthickness=0,bg='#121417')
 canvas.pack()
 state={'busy':False,'error':False,'image':None,'closed':False}
 def show(img):
  state['image']=ImageTk.PhotoImage(img)
  canvas.delete('all');canvas.create_image(0,0,image=state['image'],anchor='nw')
 def send(action,*args):
  if demo or state['busy'] or state['error'] or state['closed']:return
  state['busy']=True;status.set('Чтение…' if action=='lcd' else 'Команда '+action)
  cmds.put((action,(*args,osd.get())))
 def clicked(e):
  if touch.get() and 0<=e.x<720 and 0<=e.y<480:send('tap',e.x,e.y)
 canvas.bind('<Button-1>',clicked)
 bar=ttk.Frame(root,padding=6);bar.pack(fill='x')
 for name in ('play','menu','i','left','up','down','right','ok','lcd','log'):
  title=dict(left='←',up='↑',down='↓',right='→').get(name,name.upper())
  ttk.Button(bar,text=title,width=8,command=lambda key=name:send(key)).pack(side='left',padx=1)
 opts=ttk.Frame(root,padding=5);opts.pack(fill='x')
 for label,var in [('Интерфейс',osd),('Касание по клику',touch),('Обновлять экран',auto)]:
  ttk.Checkbutton(opts,text=label,variable=var).pack(side='left',padx=8)
 ttk.Label(root,textvariable=status,padding=6,wraplength=700).pack(anchor='w')
 def poll():
  try:
   what,value=events.get_nowait()
   state['busy']=False
   if what=='image':
    img,value=value;show(img)
   if what=='error':
    state['error']=True;auto.set(False)
   status.set(value)
  except queue.Empty:pass
  if auto.get():send('lcd')
  root.after(100,poll)
 def close():
  state['closed']=True;auto.set(False);cmds.put(('close',()))
  root.destroy()
 root.protocol('WM_DELETE_WINDOW',close)
 if demo:
  show(Image.open(D/'report/screen-720x480.png'))
  root.after(350,close)
 else:
  threading.Thread(target=work,args=(cmds,events),daemon=False).start()
  send('lcd')
 root.after(100,poll)
 root.mainloop()
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--demo',action='store_true')
 main(p.parse_args().demo)
