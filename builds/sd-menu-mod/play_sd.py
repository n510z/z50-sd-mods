"""Manual QEMU panel for Z50 MOD. Run pythonw -B play_sd.py lcd."""
import os,sys,queue,threading,time,tempfile,traceback
from pathlib import Path
log=Path(tempfile.gettempdir())/('z50-play-%s.log'%os.getpid())
sys.stdout=sys.stderr=log.open('w',encoding='utf-8',buffering=1)
import tkinter as tk
from PIL import Image,ImageTk
root=tk.Tk()
root.title('Nikon Z50   /   SD MOD 1.2     •     QEMU')
bg='#11161d'
root.configure(bg=bg)
root.resizable(False,False)
def label(text,size=11,color='#d3dce7',**kw):
    return tk.Label(root,text=text,bg=bg,fg=color,font=('Segoe UI',size),**kw)
label('NIKON  Z50     /     SD MOD',13,'#ffcf3c').grid(row=0,column=0,sticky='w',padx=18,pady=10)
status=label('Запуск QEMU…',10)
status.grid(row=0,column=0,sticky='e',padx=18)
screen=tk.Canvas(root,width=720,height=480,highlightthickness=0,bg='#07090b')
screen.grid(row=1,column=0,padx=14)
screen.create_text(360,230,text='Идёт загрузка камеры и виртуальной SD…',font=('Segoe UI',15),fill='#e4e7ed')
screen.create_text(360,265,text='Меню дополнений откроется автоматически',font=('Segoe UI',11),fill='#a5b1c0')
panel=tk.Frame(root,bg=bg)
panel.grid(row=2,column=0,pady=(12,6))
q=queue.Queue()
events=queue.Queue()
quit_event=threading.Event()
ready=False
held=set()
buttons=[]
def press(k):
    if not ready:return
    if k=='sd':
        while not q.empty():q.get_nowait()
    if q.qsize()<12:
        q.put(k)
        if q.qsize()>1:status.config(text='В очереди    '+str(q.qsize()))
    else:status.config(text='Очередь заполнена')
for title,key in [('SD','sd'),('MENU','menu'),('i','i'),('◀','left'),('▲','up'),('▼','down'),('▶','right'),('OK','ok'),('REC','rec')]:
    b=tk.Button(panel,text=title,command=lambda k=key:press(k),width=5,height=1,font=('Segoe UI',12,'bold'),
                bg='#ffcf3c' if key=='ok' else '#293442',fg='#101010' if key=='ok' else '#ff8282' if key=='rec' else 'white',
                disabledforeground='#88909c',activebackground='#eeb72a',state='disabled',relief='flat',takefocus=False)
    b.pack(side='left',padx=4)
    buttons.append(b)
label('Стрелки — выбор     Enter — OK     Esc — MENU     I — i     R — REC',10).grid(row=3,column=0,pady=(0,5))
label('SD — вернуть дополнения     •     При ошибке камеры SD перезапустит стенд',10,'#94a6ba').grid(row=4,column=0,pady=(0,12))
mapping=dict(Left='left',Right='right',Up='up',Down='down',Return='ok',Escape='menu',i='i',r='rec',m='menu')
def keyevent(ev):
    k=mapping.get(ev.keysym)
    if not k:k={73:'i',82:'rec',77:'menu',13:'ok',27:'menu'}.get(ev.keycode)
    if k and ev.keycode not in held:
        held.add(ev.keycode)
        press(k)
root.bind('<KeyPress>',keyevent)
root.bind('<KeyRelease>',lambda e:held.discard(e.keycode))
root.bind('<FocusOut>',lambda e:held.clear())
root.protocol('WM_DELETE_WINDOW',quit_event.set)
class Done(Exception):pass
class Restart(Exception):pass
def worker():
    try:
        import record,json
        from key_wait import key_wait
        from qemu_test import z50_input
        from zipfile import ZipFile
        archive=record.OUT/'Z50-MOD-card.zip'
        release=json.loads((record.OUT/'release.json').read_text())
        if record.sha(archive.read_bytes())!=release['archive_sha256'] or record.sha(record.EG.read_bytes())!=release['eg_sha256']:
            raise ValueError('Release mismatch')
        with ZipFile(archive) as z:files={n:z.read(n) for n in z.namelist()}
        fat=record.fat
        record.fat=lambda path:fat(path,files)
        def probe(s,report,folder):
            print('Ready for EXMCU input',flush=True)
            def frame():
                src=s.graphics/'gui-latest.ppm'
                try:
                    with Image.open(src) as im: events.put(('frame',im.copy()))
                except OSError:pass
            def key(k):
                print(z50_input.queue_mcu_key(s.device_options,k),flush=True)
            def run(t):
                if quit_event.is_set():raise Done()
                s.run_for(t)
                frame()
            events.put(('status','Открываю меню Nikon…'))
            frame()
            def is_active():
                return int.from_bytes(s.remote.memory(0xd0395ee0,4),'little')==0x314e5552
            def wait_for_sd():
                for _ in range(14):
                    run(.5)
                    if is_active():
                        # The loader can become active before the OSD draw.
                        run(3)
                        return is_active()
                return False
            def open_sd():
                if is_active():
                    key('menu')
                    run(7)
                for attempt in range(3):
                    key('left')
                    if wait_for_sd():return True
                return False
            key('menu')
            run(8)
            if not open_sd():
                print('Retry from Nikon MENU',flush=True)
                key('menu')
                run(7)
                open_sd()
            if not is_active():raise Restart()
            print('interactive',s.graphics,flush=True)
            events.put(('ready',True))
            last=time.monotonic()
            while not quit_event.is_set():
                try:k=q.get(timeout=.04 if time.monotonic()-last<6 else .25)
                except queue.Empty:
                    if time.monotonic()-last<6 or not is_active():run(.38)
                    continue
                events.put(('status','Кнопка    '+k.upper()))
                if k=='sd':
                    if not open_sd():
                        key('menu')
                        run(8)
                        if not open_sd():
                            events.put(('status','Перезапуск QEMU…'))
                            raise Restart()
                else:
                    key(k)
                    key_wait(s,k,run,minimum=2.5 if is_active() else 2)
                last=time.monotonic()
                events.put(('status','Готово   •   EXMCU'))
            raise Done()
        record.buttons=probe
        os.environ['Z50_RETRY_PRE_LV']='1'
        stalls=0
        while not quit_event.is_set():
            try:record.record('lcd' if record.lcd else 'keys')
            except record.StartupStalled:
                stalls+=1
                if stalls>=4:raise
                print('Retry before first key',stalls,flush=True)
                events.put(('status','Повтор загрузки Live View…'))
                continue
            except Restart:
                events.put(('ready',False))
                while not q.empty():q.get_nowait()
                continue
            break
    except Done:pass
    except BaseException as exc:
        traceback.print_exc()
        events.put(('failed',str(exc)[:52]))
    finally:events.put(('end',None))
started=time.monotonic()
ended=False
def update():
    global ready,ended
    while not events.empty():
        kind,obj=events.get()
        if kind=='frame':
            screen.photo=ImageTk.PhotoImage(obj)
            screen.delete('all')
            screen.create_image(0,0,image=screen.photo,anchor='nw')
        if kind=='ready':
            if not obj:
                ready=False
                for b in buttons:b.config(state='disabled')
                status.config(text='Запуск QEMU…')
                continue
            ready=True
            for b in buttons:b.config(state='normal')
            status.config(text='Готово   •   EXMCU')
            root.lift()
            root.focus_set()
        if kind=='status':status.config(text=obj)
        if kind=='failed':status.config(text='Сбой QEMU   '+obj,fg='#ff8680')
        if kind=='end':
            ended=True
            for b in buttons:b.config(state='disabled')
    if quit_event.is_set():
        if ended:root.destroy();return
        status.config(text='Завершение эмуляции…')
    elif not ready and not ended and status.cget('text').startswith('Запуск'):
        status.config(text='Запуск QEMU    %d с'%int(time.monotonic()-started))
    root.after(100,update)
threading.Thread(target=worker,daemon=True).start()
update()
root.mainloop()

