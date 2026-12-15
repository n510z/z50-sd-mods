from lcd_osd import *
def do(which,tag,*params):
 with camera() as cam:
  c=lc.Cam(cam)
  assert cam.device_info()['model'].strip()=='Z 50'
  b=c.prop(0x5001)
  print('battery',b,flush=True)
  assert b>=30 and c.prop(0xd1a6)==1 and read(cam,10)[0]==0
  if which!='view':
   if which=='tap':
    x,y=map(int,params);cmd,idx=9,x+(y<<16)
   else:cmd,idx=7,xm.KEYS.index(which)
   with (p/(tag+'-event.jsonl')).open('x') as out:
    print(json.dumps(dict(key=which,idx=idx)),file=out,flush=True)
    h,_=xm.request(cam,cmd,idx)
    print(json.dumps(h),file=out,flush=True)
    print('pulse',h[4],flush=True)
   time.sleep(.7)
  j=xm.journal(cam);print('samples',j['player_samples'],flush=True)
  (p/(tag+'-status.json')).write_text(json.dumps(j,indent=2))
  raw,v,_,_=monitor.receive(cam,1)
  print('screen',v['flags'],v['lcd'])
  if v['flags']&4:
   im,_,meta=xm.capture(cam)
   im.save(p/(tag+'.png'))
  else:osd(cam,tag)
if __name__=='__main__':do(*sys.argv[1:])
