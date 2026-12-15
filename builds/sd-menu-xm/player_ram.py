from check_play_once import *
def main():
 folder=p/datetime.datetime.now().strftime('player-ram-%H%M%S-%f')
 folder.mkdir()
 print(folder,flush=True)
 with camera() as cam:
  info=cam.device_info()
  c=lc.Cam(cam)
  assert info['model'].strip()=='Z 50'
  b=c.prop(0x5001);print('battery',b,flush=True)
  assert b>=30 and c.prop(0xd1a6)==1 and read(cam,10)[0]==0
  j=xm.journal(cam)
  print('n',j['player_samples'],'log',j['total'])
  d=dict(battery=b,mode=read(cam,8),layout=read(cam,9),journal=j)
  (folder/'state.json').write_text(json.dumps(d,indent=2))
  if j['player_samples']:
   raw,h,a,b=monitor.receive(cam,0)
   (folder/'player.pkt').write_bytes(raw)
   (folder/'header.json').write_text(json.dumps(h,indent=2))
   print(h,flush=True)
   if a:a.save(folder/'input.png')
   if b:b.save(folder/'lcd.png')
   monitor.dashboard((h,a,b),caption='Nikon Z 50 / XM / RAM').save(folder/'compare.png')
if __name__=='__main__':main()
