"""Nikon Z50 C2.60 XA only. Read-only fixed LUT reports. No service login."""
import sys,time,json,struct,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
TAG=0x3141585a
def probe(send):
    code,words=send(0x94fd,(0xfeed,0,TAG,0,0))
    if code!=0x2001 or list(words)[:3]!=[0x2001,TAG,1]:
        raise RuntimeError('No XA telemetry on this camera: '+hex(code))
    return list(words)
def read_lut(send):
    pages={0:probe(send)}
    if pages[0][3]!=1:return dict(version='XA',movie=False,pages=pages)
    for k in [1,2,3,4,5,6,7,1]:
        outer,words=send(0x94fd,(0xfeed,k,TAG,0,0))
        if outer!=0x2001 or len(words)!=5:raise RuntimeError((k,outer,words))
        if k in pages and pages[k]!=list(words):raise RuntimeError('LUT changed during the read. Retry after closing the menu.')
        pages[k]=list(words)
    result=dict(version='XA',movie=True,pages=pages)
    if pages[1][0]==0x2001:
        _,effect,epoch,last,flags=pages[1]
        result.update(effect=effect,epoch=epoch,last_live_effect=last,trial=bool(effect&128),direct=bool(flags&1),blocked=bool(flags&2),scan=bool(flags&4),lcd=bool(flags&64),rec=bool(flags&128))
        if pages[2][0]==0x2001:
            result['saved_name']=struct.pack('<3I',*pages[2][1:4]).split(b'\0')[0].decode('ascii','replace')
            result['generation']=pages[2][4]
        if pages[5][0]==0x2001 and ((effect>>3)&7) in (3,4) and not effect&128:
            k=((effect>>3)&7)-3
            result['cube_crc32'],result['profile_crc32']=[hex(v) for v in pages[5][1+2*k:3+2*k]]
        for j in (0,1):
            if pages[3+j][0]==0x2001:
                _,seen,processed,mask,flags=pages[3+j]
                result['imp'+str(j)]=dict(seen=hex(seen),epoch=processed,mask=hex(mask),busy=bool(flags&1),handle=bool(flags&2),applied=flags>>8)
            if pages[6+j][0]==0x2001:
                _,delta,base,calc,nz=pages[6+j]
                result['bank'+str(j)]=dict(computed_vs_stock=delta,readback_vs_stock=base,readback_vs_computed=calc,nonzero=nz)
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',action='store_true',help='Temporarily start USB Live View if currently off, then restore it')
    args=p.parse_args()
    sys.path.insert(0,str(HERE.parents[1]/'emulator/tools/z50_usb'))
    from z50_ptp import WpdCamera
    with WpdCamera() as c:
        info=c.device_info()
        if (info['model'],info['version'])!=('Z 50','V2.60'):raise RuntimeError('Only Nikon Z50 C2.60')
        out={'initial':read_lut(c.send)}
        if args.live and out['initial']['movie']:
            status,resp=c.read(0x1015,(0xd1a2,))
            if resp[0]!=0x2001 or not status:raise RuntimeError('Unknown LV state')
            start=int.from_bytes(status,'little')==0
            if start and c.send(0x9201)[0]!=0x2001:raise RuntimeError('USB Live View not available')
            try:
                time.sleep(1)
                out['live']=read_lut(c.send)
            finally:
                if start:out['lv_end']=hex(c.send(0x9202)[0])
        print(json.dumps(out,indent=2))
        path=HERE/'report'/time.strftime('usb-xa-%Y%m%d-%H%M%S.json')
        with path.open('x') as f:json.dump(out,f,indent=2)
if __name__=='__main__':main()
