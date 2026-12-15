import sys,struct,binascii,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'builds/sd-menu-wz'))
import numpy as np
from direct4 import T,TI,C,AX,HW,forward,encode,decode,quantize
from fit_sectors import samples
chips={'leaf':[70,125,45],'olive':[143,162,53],'pine':[29,78,41],'green':[54,161,88],'teal':[48,132,120],'yellow':[231,199,53],'ochre':[197,146,52],'orange':[228,111,46],'red':[195,43,40],'sky':[85,154,221],'blue':[46,83,171],'cyan':[58,177,190],'skin':[195,144,119],'darkskin':[115,82,68],'pink':[202,110,140],'violet':[114,69,161],'shade':[45,45,45],'grey':[128]*3,'white':[225]*3,'lamp':[250,180,95]}
if __name__=='__main__':
 for k,v in chips.items():
  y,u,r=T@np.array(v)
  print(k,round(np.arctan2(r,u)*16/np.pi%32,2),round(y))
