"""Classify a saved PLAY 4 packet from original/copy playback of DSC_0068.MOV."""
from prepare import *
import sys
sys.path.insert(0,str(ROOT.parent/'sd-menu-xm-play4'))
import read4
def make_ref():
 original=read4.refs(OG)[0]
 with av.open(str(ROOT/'out/Z50PLAY/3CAF8C06.MOV')) as m:
  alt=np.stack([np.frombuffer(fr.planes[0],np.uint8).reshape(-1,fr.planes[0].line_size)[read4.Y,read4.X] for fr in m.decode(video=0)])
 refs=np.vstack([original,alt])
 check(refs.shape==(102,20) and len(np.unique(refs[:,:10],axis=0))==102,'reference not unique')
 return refs
def classify(sig,refs):
 idx=np.where(np.all(refs[:,:10]==sig[:10],axis=1))[0]
 if len(idx)!=1:return {'source':'unknown'}
 i=int(idx[0])
 d=abs(sig[10:].astype(int)-refs[i,10:])
 return dict(source='companion' if i>=51 else 'original',frame=i%51+1,lower_exact=int((d==0).sum()),lower_mae=float(d.mean()))
def inspect(packet,refs):
 return [dict(call=seq,slot=slot,**classify(values,refs)) for seq,slot,values in read4.extract(packet)]
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 opt=ap.add_mutually_exclusive_group(required=True)
 opt.add_argument('--camera',action='store_true')
 opt.add_argument('--test',action='store_true')
 opt.add_argument('--packet',type=Path)
 arg=ap.parse_args()
 if arg.camera:
  read4.D=ROOT
  path=read4.grab()
 elif arg.test:path=ROOT.parent/'sd-menu-xm-play4/report/check-20261216-101900-741220/player.pkt'
 else:path=arg.packet
 refs=make_ref()
 rows=inspect(path.read_bytes(),refs)
 print(rows)
 if arg.test:
  check([r['frame'] for r in rows]==[1,3,7,11] and all(r['source']=='original' for r in rows),'physical baseline')
  for i,v in enumerate(refs):
   result=classify(v,refs)
   check(result['source']==('companion' if i>=51 else 'original') and result['frame']==i%51+1 and result['lower_exact']==10,'classifier')
  (ROOT/'report/signatures.json').write_text(json.dumps(dict(unique=len(refs),original_camera=rows,companion_camera_tested=False),indent=2))
 elif arg.camera:path.with_suffix('.json').write_text(json.dumps(rows,indent=2))
