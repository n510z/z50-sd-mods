"""Live test of the native size handshake only. No capture, no flash or debug writes."""
from inspect_xj import *
MAGIC=0x3154474f
def main():
 start=time.monotonic()
 path=D/'report'/datetime.datetime.now().strftime('switch-usb-%Y%m%d-%H%M%S.jsonl')
 print(path,flush=True)
 with path.open('x') as fp,camera() as cam:
  c=lc.Cam(cam)
  def emit(**d):
   fp.write(json.dumps(dict(t=round(time.monotonic()-start,4),**d))+'\n');fp.flush()
  def snap(phase):
   row=state(cam)
   emit(phase=phase,**row,events=movie_events(c))
   print(phase,row['props'],*[hex(row[a]) for a in ('request','active','tall','map','imp','ring','preview','capacity','sensor_word','guard')],row['rec'],row['error'],flush=True)
   return row
  def observe(phase,sec):
   deadline=time.monotonic()+sec
   while time.monotonic()<deadline:
    row={}
    for k in (12,14,9,13,8,10,11):
     row.update(zip(labels[k],read(cam,k)))
     row['t'+str(k)]=round(time.monotonic()-start,5)
    emit(phase=phase,**row)
    if row['rec'] or row['error']:break
    time.sleep(.035 if phase in ('return','fhd') else .10)
   return snap(phase+'-stable')
  assert cam.device_info()['model'].strip()=='Z 50' and cam.device_info()['version']=='V2.60'
  old=snap('initial')
  assert old['battery']>=40 and old['props']['0xd1a6']==1 and all(old['props'][k]==0 for k in ('0xd1f0','0xd1a2','0xd0a0'))
  assert old['active']==old['request']==MAGIC and old['map']==old['tall']==old['rec']==old['error']==0
  assert old['capacity']==0x25464000 and old['guard']!=0x52353247
  try:
   c.set_prop(0xd1f0,1)
   row=observe('application',1)
   assert not row['rec'] and not row['error'] and row['props']['0xd1f0']==1
   try:
    c.set_prop(0xd0a0,7)
    row=observe('fhd',3.2)
    assert row['props']['0xd0a0']==7 and not row['rec'] and not row['error']
   finally:
    if c.prop(0xd0a0)==7 and not read(cam,10)[0]:
     c.set_prop(0xd0a0,0)
     row=observe('return',3.3)
     assert row['props']['0xd0a0']==0
  finally:
   if c.prop(0xd1f0)==1:c.set_prop(0xd1f0,0)
   after=observe('restored',1.2)
   assert after['props']['0xd1f0']==after['props']['0xd0a0']==after['rec']==0
if __name__=='__main__':main()
