from pathlib import Path
import json,math,hashlib,shutil,os,binascii
import numpy as np
from colors import TI
D=Path(__file__).resolve().parent
def make():
    patches=[]
    def put(label,rgb):
        rgb=list(map(int,rgb))
        assert len(rgb)==3 and 0<=min(rgb) and max(rgb)<=255
        patches.append(dict(name=label,rgb=rgb))
    for i in [8,16,24,32,48,64,80,96,112,128,144,160,184,208,228,244]: put('neutral'+str(i),[i]*3)
    for Y,sat in [(0.24,.102),(.49,.235),(.76,.104)]:
        for j in range(32):
            a=j*math.pi/16
            ray=TI@np.array([0,math.cos(a),math.sin(a)])
            radius=min(sat,(.965-Y)/ray.max(),(Y-.035)/-ray.min())
            put('Y%.2f-sector%02d'%(Y,j),np.rint((Y+radius*ray)*255))
    for j,rgb in enumerate([(34,66,24),(58,104,29),(70,125,45),(143,162,53),(184,207,68),(68,158,65),(135,207,94),(58,152,106),(48,132,120),(13,42,44),(45,130,134),(58,177,190),(85,154,221),(46,83,171),(106,72,154),(205,75,162)]):
        put('foliage-sky-%02d'%j,rgb)
    for j,rgb in enumerate([(70,47,37),(115,82,68),(154,107,86),(195,144,119),(225,184,155),(241,207,181),(226,173,144),(204,105,95),(195,43,40),(229,105,38),(231,199,53),(250,180,95),(238,217,174),(195,193,189),(125,130,131),(36,37,40)]):
        put('skin-lights-%02d'%j,rgb)
    assert len(patches)==144
    rects=[]
    for j,p in enumerate(patches):
        x,y=100*(j%16),100*(j//16)
        p['center']=[x+50,y+50]
        rects.append('<rect x="%d" y="%d" width="96" height="96" fill="#%02x%02x%02x"/>'%(x+2,y+2,*p['rgb']))
    html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nikon Z 50 · 144 цвета · F11 для полного экрана</title>
<style>
*{box-sizing:border-box}body{margin:0;height:100vh;background:#303030;display:grid;place-items:center;overflow:hidden;cursor:none}
svg{display:block;width:min(96vw,168vh);height:auto;max-height:96vh}
</style>
<body ondblclick="if(!document.fullscreenElement) document.documentElement.requestFullscreen();else document.exitFullscreen()">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="-75 -50 1750 1000" aria-label="Снимите всю таблицу с четырьмя метками. Для полного экрана нажмите F11.">
<rect x="-22" y="-22" width="1644" height="944" fill="#171717"/>
<path d="M-11 82V-11H82M1518 -11H1611V82M1611 818V911H1518M82 911H-11V818" fill="none" stroke="#ededed" stroke-width="12"/>
<circle cx="-43" cy="-11" r="9" fill="#eee"/>
"""+'\n'.join(rects)+"""
</svg></body></html>"""
    target=D/'out/Z50COLOR.HTM'
    target.write_text(html,encoding='utf8')
    (D/'report/patches.json').write_text(json.dumps(dict(bounds=[0,0,1600,900],anchors=[[-11,-11],[1611,-11],[1611,911],[-11,911]],patches=patches),indent=1))
    return target
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
    assert __debug__
    (D/'out').mkdir(exist_ok=True)
    chart=make()
    import xml.etree.ElementTree as ET
    raw=chart.read_text(encoding='utf8')
    svg=ET.fromstring(raw[raw.index('<svg'):raw.index('</svg>')+6])
    cells=[el.attrib for el in svg if el.get('width')=='96']
    assert len(cells)==144 and len(set((p['x'],p['y']) for p in cells))==144
    print(chart, len(cells), sha(chart))
