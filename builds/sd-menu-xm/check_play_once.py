from log_xl import *
import xm,monitor
p=D/'report'/'play-20261216-091727'
def run(action):
 folder=p/datetime.datetime.now().strftime('%H%M%S-%f')
 folder.mkdir()
 print(folder,flush=True)
 with camera() as cam:
  c=lc.Cam(cam)
  info=cam.device_info()
  assert info['model'].strip()=='Z 50' and info['version']=='V2.60'
  def check():
   b=c.prop(0x5001)
   print('battery',b,flush=True)
   assert b>=30 and c.prop(0xd1a6)==1 and c.prop(0xd1f0)==0
   assert read(cam,10)[0]==0
  def snap(tag):
   check()
   j=xm.journal(cam)
   print('play',j['player_samples'],'REC events',j['total'],flush=True)
   (folder/(tag+'.json')).write_text(json.dumps(j,indent=2))
   try:
    pic,planes,meta=xm.capture(cam)
    (folder/(tag+'-lcd.json')).write_text(json.dumps(meta))
    print(meta['seconds'],flush=True)
   except Exception as e:
    print('lcd',e)
    raw,h,a,pic=monitor.receive(cam,1)
    print('live',h['flags'],h['seq'])
   if pic:pic.save(folder/(tag+'.png'))
   if j['player_samples']:
    try:
     raw,h,src,screen=monitor.receive(cam,0)
     (folder/(tag+'.pkt')).write_bytes(raw)
     (folder/(tag+'-player.json')).write_text(json.dumps(h,indent=2))
    except Exception as ex:print(ex)
  if action=='view':return snap('view')
  check()
  j=xm.journal(cam)
  (folder/'before.json').write_text(json.dumps(j,indent=2))
  assert action in ('play','ok','left','right','menu')
  with (p/(action+'-once.jsonl')).open('x') as f:
   f.write(json.dumps(dict(action=action,time=time.time()))+'\n');f.flush()
   h,_=xm.request(cam,7,xm.KEYS.index(action))
   print('key',action,h[4],flush=True)
   f.write(json.dumps(dict(h=h))+'\n')
  time.sleep(.85)
  snap('after')
if __name__=='__main__':run(sys.argv[1])
