"""SD paths. Golden spiral sampled more densely at its outer edge."""
from math import pi,log,sqrt,exp,cos,sin
from pathlib import Path
CARD=Path(__file__).resolve().parent/'card'
def generate():
    def write(name,text):
        data=text.encode('ascii')
        assert len(data)<512
        (CARD/name).write_bytes(data)
    phi=(1+sqrt(5))/2
    b=2*log(phi)/pi
    end=5.5*pi
    pts=[]
    for i in range(60):
        t=-2*log(1-(1-exp(-b*end/2))*i/59)/b
        r=exp(-b*t)
        pts.append((-r*cos(t-.22),-r*sin(t-.22)))
    x,y=zip(*pts)
    scale=lambda v,a:round(1000*(v-min(a))/(max(a)-min(a)))
    coords=''.join(f'{scale(u,x)},{scale(v,y)}\n' for u,v in pts)
    for flip,suffix in enumerate(['','X','Y','XY']):
        write('SPIRAL'+suffix+'.GDE',f'Z50PATH 1|FFD247|{flip}\n'+coords)
    write('DIAG.GDE','Z50GRID 2|E5F6FF\n0,0,1000,1000\n0,1000,1000,0\n')
    write('TRIANGLE.GDE','Z50GRID 2|8CFFDB\n0,0,1000,1000\n0,1000,240,240\n1000,0,760,760\n')
    head=(CARD/'MOD09.Z50').read_text().split('guide|')[0]
    rows=[('SPIRAL','SPIRAL LOWER RIGHT'),('SPIRALX','SPIRAL LOWER LEFT'),
          ('SPIRALY','SPIRAL UPPER RIGHT'),('SPIRALXY','SPIRAL UPPER LEFT'),
          ('GOLD','GOLDEN GRID'),('THIRDS','RULE OF THIRDS'),('FRAME','90% SAFE FRAME'),
          ('TRIANGLE','GOLDEN TRIANGLE'),('DIAG','DIAGONALS')]
    write('MOD09.Z50',head+''.join(f'guide|{n}.GDE|{label}\n' for n,label in rows)+'guide|OFF|GUIDES OFF\n')
if __name__=='__main__':generate()

