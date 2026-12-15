"""Short WV clips using the verified S239 paths. No firmware installation."""
import argparse,datetime
from og30 import HERE,gate30
from s228_wide import capture,check_args
from s230_record import identify
from s208_wi import camera,lc,require
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('mode',choices=['wide','og30','og25'])
 p.add_argument('--seconds',type=int,choices=range(3,11),default=6)
 p.add_argument('--dry',action='store_true')
 a=p.parse_args()
 step={'wide':'4096s','og25':'guard'}.get(a.mode)
 folder=HERE.parents[1]/'emulator/reports/s239-evidence'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f-{}'.format(a.mode))
 opts=dict(lean=True,wt25=True,gap=2)
 if step:check_args(step,a.seconds,**opts)
 print(a.mode,a.seconds,folder,flush=True)
 if a.dry:return
 with camera() as cam:
    c=lc.Cam(cam)
    require(c.prop(0x5001)>=40 and c.identity()=={'version':148,'movie_gate':1} and identify(c)=='WV','WV only, battery >=40%')
    require(c.prop(0xd0a0)==1 and c.prop(0xd0a7)==0 and c.prop(0xd1f0)==0,'Select regular UHD25 MOV')
    require(c.word(0xd0395ef0)!=0x314d4453,'Use a fresh WV session without SD modules or LUTs')
 if step:capture(folder,step,a.seconds,**opts)
 else:gate30(folder,a.seconds)
if __name__=='__main__':main()
