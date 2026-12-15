"""Build a self-contained visual comparison from the actual quantized profiles."""
from direct4 import ROOT,decode,forward,samples
from fit_sectors import predict
import numpy as np, json, colorsys

def chart():
    stats=json.loads((ROOT/'report/direct-fit.json').read_text())
    inp=np.array([colorsys.hsv_to_rgb(i/24,s,v)
                  for s,v in [(.95,1),(.65,.7),(.45,.35)] for i in range(24)]
                 +[(t,t,t) for t in np.linspace(0,1,24)])
    labels=['Яркие цвета','Средние тона','Тени','Шкала серого']
    rows=['Без LUT','H32','Direct-ISP','Исходный LUT']
    def chips(values):
        return ''.join('<span style="background:rgb(%d,%d,%d)" title="RGB %d, %d, %d"></span>'%
            (tuple(rgb)*2) for rgb in np.rint(values*255).astype(int))
    html="""<!doctype html><html lang="ru"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Цветовые профили WU</title><style>
    body{max-width:1020px;margin:40px auto;padding:0 18px;color:#ededed;background:#17181a;font:16px system-ui}
    h1{font-size:28px}p{color:#c4c5c7}h2{font-size:16px;margin:22px 0 8px;color:#f8d551}
    .row{display:grid;align-items:center;grid-template-columns:120px repeat(24,1fr);font-size:14px}
    span{height:26px}span:hover{outline:2px solid white;z-index:1}
    select{font:inherit;padding:6px;background:#323336;color:white}b{font-weight:500}
    @media(max-width:520px){.row{grid-template-columns:85px repeat(24,1fr);font-size:12px}}
    </style><h1>Nikon Z50 · Сравнение цвета WU</h1>
    <p>Модель на ПК с синтетическими цветами. Реальный цвет экрана и записи ещё предстоит измерить.</p>
    <label>Профиль <select onchange="document.querySelectorAll('section').forEach((s,i)=>s.hidden=i!==this.selectedIndex)">"""
    names=['IRVIBES','ARCTIC','EMBER','NORDIC','SILVER','SUNSET','LUT01']
    html+=''.join('<option>'+k+'</option>' for k in names)+'</select></label>'
    for k in names:
        path=(ROOT/('out/library' if k=='LUT01' else 'card')/(k+'.Z3D'))
        x,y=samples(path,inp)
        h=np.frombuffer((ROOT/'out/hue'/(k+'.H32')).read_bytes(),'<i2',192,8).reshape(6,32)
        d=decode((ROOT/'out/direct'/(k+'.D4P')).read_bytes())
        a=[inp,predict(x,h),forward(x,d),y]
        st=stats['profiles'][path.name]
        html+=('<section>' if k==names[0] else '<section hidden>')+(
            '<p>Среднеквадратичная ошибка RGB на 32 768 цветах из диапазона 0–255. H32 %.2f · Direct-ISP %.2f</p>'%
            (st['h32'],st['direct4'])).replace('.',',')
        for i,label in enumerate(labels):
            html+='<h2>'+label+'</h2>'
            for r,v in zip(rows,a):
                html+='<div class="row"><b>'+r+'</b>'+chips(v[24*i:24*i+24])+'</div>'
        html+='</section>'
    html+='<p>Наведите курсор на образец, чтобы увидеть RGB. Референс получен тетраэдральной интерполяцией Z3D. Модель использует полный диапазон BT.709.</p></html>'
    assert html.count('<span ')==2688
    (ROOT/'report/compare.html').write_text(html,encoding='utf-8')

if __name__=='__main__':chart()
