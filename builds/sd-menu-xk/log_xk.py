"""XK-only fixed diagnostic views. Reads no video data. No REC, settings, RAM or media writes."""
import argparse,datetime,json,sys,time
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'s174-tools'))
from s208_wi import camera,lc
from s230_record import movie_events
TAG=0x3141585a
labels={8:['request','active','tall','map'],9:['imp','ring','preview','capacity'],
        10:['rec','error','pending','depth'],11:['encoded','avc1','sensor_word','guard'],
        12:['deferred','busy1b','wait1c','wait1d'],13:['pool1c','pool1d','busy2d','busy2e'],14:['busy1c','busy1d','capacity1d','capacity1b']}
def read(cam,k):
 rc,p=cam.send(0x94fd,(0xfeed,k,TAG,0,0))
 if rc!=0x2001 or not p or len(p)!=5 or p[0]!=0x2001:raise RuntimeError(f'XK page {k} unavailable {rc:#x} {p}')
 return p[1:]
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--seconds',type=int,choices=range(1,121),default=20)
 args=ap.parse_args()
 dst=D/'report'/datetime.datetime.now().strftime('xk-usb-%Y%m%d-%H%M%S.jsonl')
 print(dst,flush=True)
 with dst.open('x',encoding='utf8') as log,camera() as cam:
  def emit(x):
   print(json.dumps(x),file=log,flush=True)
  c=lc.Cam(cam)
  info=cam.device_info()
  assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
  try:
   bat=c.prop(0x5001)
   emit(dict(battery=bat,model=info['model'],version=info['version']))
   if bat is None or bat<30:raise RuntimeError('Charge battery')
   if list(read(cam,0))[:3]!=[TAG,1,1]:raise RuntimeError('Need XK video mode')
   start=time.monotonic()
   i=0
   while time.monotonic()-start<args.seconds:
    row={}
    stamps={}
    if i%10==0:
     bat=c.prop(0x5001)
     if bat is None or bat<30:raise RuntimeError('Charge battery')
     row['battery']=bat
    for k in ([12,14,9,13,8,10,11] if i%5==0 else [10,11]):
     row.update(zip(labels[k],read(cam,k)))
     stamps[k]=round(time.monotonic()-start,5)
    if 'capacity' in row:
     row['wv_layout']=[row[k] for k in labels[9]]==[0xf236ac00,0x8af00000,0xb987d000,0x2e97d000] and row['map']==0x33475657 and row['pool1c']==0xf1c5ac00 and row['pool1d']==0xede3b000 and row['capacity1d']==0x3e1fc00 and not row['busy1d'] and not row['wait1d']
    row['events']=movie_events(c)
    emit(dict(time_s=stamps,**row))
    if i%5==0:print(stamps[11],row['wv_layout'],row['rec'],row['pending'],row['depth'],row['encoded'],flush=True)
    i+=1
    time.sleep(.15)
  except Exception as e:
   emit(dict(error=str(e)))
   raise
if __name__=='__main__':main()
