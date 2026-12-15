from cal2_data import *
import html,csv
rows=json.loads((W/'results.json').read_text())
ids=[r['i'] for r in rows if r['old'] is not None]
def mean(key):return np.mean([rows[i-1][key] for i in ids])
def dec(x):return ('%.2f'%x).replace('.',',') if x is not None else '—'
a,b=mean('old'),mean('photo')
def grid(i):
 return ''.join('<div><p>'+name+'</p><div class="colors">'+''.join('<i title="№%d · %d %d %d" style="background:rgb(%d,%d,%d)"></i>'%(j+1,*c,*c) for j,c in enumerate(np.rint(data).astype(int)))+'</div></div>' for name,data in [('OFF · DSC_0151',p[0]),('Замер JPEG · DSC_%04d'%(151+i),p[i]),('Цель · Z3D',target(i,p[0]))])
report="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Z50 · Picture Control</title>
<style>body{font:16px/1.5 system-ui;margin:auto;padding:4vw;max-width:980px;background:#121922;color:#e3ebf1}h1{font-size:clamp(24px,4vw,44px);line-height:1.1}h2{margin:36px 0 12px;font-size:21px}p{max-width:86ch}a,b,small{color:#ffcd7a}strong{font-size:30px;color:#65dfbb}article{padding:16px 0;border-top:1px solid #344352}table{border-collapse:collapse;width:100%;font:14px/1.6 system-ui;font-variant-numeric:tabular-nums}th,td{padding:6px;text-align:right;border-bottom:1px solid #344352}th:first-child,td:first-child{text-align:left}tr:hover{background:#25323d}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:12px}.colors{display:grid;grid-template-columns:repeat(16,1fr);gap:1px}i{aspect-ratio:1}summary{color:#a4cffe;cursor:pointer}details{padding:5px 0}footer{padding-top:26px}</style><body>
<small>NIKON Z50　/　XZ　/　ПРОФИЛИ ZC</small>
<h1>Цвет через Picture Control</h1>
<p>При первом включении выбран OFF. Выберите один из 17 стилей в Picture Control и подтвердите кнопкой OK. Стиль остаётся активным при смене фото и видео. Камера запоминает выбор. Чтобы отключить эффект, выберите DISABLE 3D LUT. Для обычной съёмки меню APPS не требуется.</p>
<h2>Две реальные серии JPEG</h2><article><strong>"""+dec(a)+' → '+dec(b)+"""</strong><br>Средняя абсолютная ошибка канала RGB из 255 по 13 сопоставимым профилям. В каждой серии для каждого стиля измерены 144 поля. Вторая серия снята с первой калибровкой. На её основе рассчитаны новые таблицы ZC. Новая версия прошла программную проверку. Для оценки фактической точности потребуется новая съёмка.</article>
<p>Цель рассчитана применением проектного Z3D к OFF каждой серии. Снимки экрана позволяют сравнить относительный эффект стилей при данных условиях освещения, экспозиции и баланса белого. Они не подтверждают абсолютную точность цвета. Во второй серии на всех фото ISO 140, 1/125 с и f/2,2. В первой серии менялось ISO.</p>
<table><thead><tr><th>Стиль</th><th>JPEG 1</th><th>JPEG 2</th><th>Видео 2</th></tr></thead>"""
for r in rows:
 report+='<tr><td>'+r['name']+'</td>'+''.join('<td>'+dec(r[k])+'</td>' for k in ['old','photo','video'])+'</tr>'
report+='''</table>
<p>Прочерк означает отсутствие сопоставимого замера. FLAT 10 SDR, FLAT 12 SDR, CINE SDR и WARM SDR сделаны на RGB-кривых. FLAT задаёт мягкий контраст SDR. Числа в названии не обозначают разрядность записи. Исходные NKC сохранены на карте.</p>
<h2>Как учитывалась видеозапись</h2>
<p>DSC_0171.MOV записан в 3840 × 2160 при 25 кадрах/с. Видеотест прервался на переходе к SEA GLASS через 33,28 с. В конце ролика повторялся один стиль. Источником прямых видеозамеров стали только семь отрезков с различимыми и согласованными изменениями. Для остальных использованы измерения JPEG и модель видеотракта. В итоговой версии у каждого профиля одна общая таблица для обоих режимов.</p>
<p>В тесте CAL VIDEO 1 CLIP исправлена повторная отправка профиля при активном сигнале подготовки камеры. В эмуляторе при моделировании пропуска SEA GLASS отработал повтор на 11-м шаге. Само переключение внутри REC остаётся экспериментальным. При обычной съёмке выбирайте стиль до REC.</p>
<h2>Поля мишени второй фотосерии</h2>'''
for i in range(1,18):report+='<details><summary>'+names[i]+'</summary><section>'+grid(i)+'</section></details>'
report+='''<footer><a href="Z50-Picture-Control-XZ.zip">Комплект для текущей карты XZ</a> · <a href="Z50-restore-menu.zip">Возврат прежнего меню и приложений</a> · <a href="measurements.csv">Замеры CSV</a><p>Для возврата распакуйте архив прежнего меню в корень этой карты с заменой пяти файлов. Исходные профили на карте сохранены.</p></footer></body></html>'''
(W/'Z50-Picture-Control.html').write_text(report,encoding='utf8')
with (W/'measurements.csv').open('w',encoding='utf-8-sig',newline='') as file:
 writer=csv.writer(file,delimiter=';')
 writer.writerow(['File','Style','Patch','Image','R','G','B','R_off','G_off','B_off','R_target','G_target','B_target'])
 for r in rows:
  i=r['i']
  for x,src in [(p,'DSC_%04d.JPG'%(151+i)),(v,'DSC_0171.MOV + %d s'%(3*i))]:
   if x is v and not r['video']:continue
   tg=target(i,x[0])
   for j in range(144):writer.writerow([r['stem'],names[i],j+1,src,*x[i,j],*x[0,j],*tg[j].round(2)])
print('metrics',a,b,100*(1-b/a))
