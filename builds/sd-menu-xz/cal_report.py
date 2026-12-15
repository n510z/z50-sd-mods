from cal_data import *
from html import escape
r=json.loads((D/'results.json').read_text())
d=r['rows']
def rgb(v):return '#%02x%02x%02x'%tuple(np.rint(v).clip(0,255).astype(int))
for z in d:
 z['original']=frames[z['i']]['name']
 for k in ['observed','off','ref','predicted']:
  if k in z:z[k]=list(map(rgb,z[k]))
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Nikon Z50 · Проверка цвета</title>
<style>
body{background:#12161b;color:#f0f3f5;font:16px/1.5 system-ui;margin:0}main{max-width:1070px;padding:4vw;margin:auto}h1{font-size:clamp(24px,4vw,44px);line-height:1.1;margin:8px 0 16px}h2{margin:32px 0 8px;font-size:22px}small,p{color:#c0cad4}a,b,header{color:#f9cc68}select,button{background:#263342;color:white;padding:10px;border:1px solid #68778a;border-radius:6px;font:inherit}button{cursor:pointer}button.on{background:#f9cc68;color:#171d22}nav{display:flex;flex-wrap:wrap;gap:8px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:24px}article>div{display:grid;grid-template-columns:repeat(16,1fr);gap:1px}i{aspect-ratio:1.14;display:block}article h3{font-size:15px;font-weight:500}p{max-width:88ch}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:7px 4px;text-align:right;border-bottom:1px solid #37414b}td:first-child,th:first-child{text-align:left}td:first-child{cursor:pointer;color:#f9cc68}#notice{background:#232b34;border-left:4px solid #f9cc68;padding:12px 16px}#extra{font-variant-numeric:tabular-nums}footer{color:#8997a9;font-size:13px;margin-top:32px}</style>
<main><header>NIKON Z50　/　XZ　/　CAL 01</header><h1>Цвет в JPEG и в записи 4K</h1>
<p>Мишень из 144 полей на экране. Фото DSC_0129–0146 и видео DSC_0150.MOV, 3840 × 2160, 25 кадров/с. Время в таблице отсчитывается от начала записи. Для каждого отрезка взята медиана центральной части полей между 0,6 и 2,6 с после смены.</p>
<nav><button id="p">Фото</button><button id="v">Видео</button><select id="choice"></select></nav>
<h2 id="title"></h2><div id="notice"></div><section id="grid"></section><p id="extra"></p>
<h2>Повторная съёмка</h2>
<p>Откройте <a href="../../lut-xv/out/Z50COLOR.HTM">ту же таблицу</a>. Зафиксируйте камеру, ручной баланс белого, экспозицию и яркость экрана. Выключите авто-ISO. Используйте один и тот же Picture Control Standard. Проверьте, что вся сетка видна и самые светлые ступени различимы.</p>
<p><b>CAL VIDEO 1 CLIP</b> в меню APPS. После исчезновения READY нажмите REC и остановите запись на 55-й секунде. <b>CAL PHOTO 18</b> в режиме фото. Выберите одиночный JPEG. После исчезновения каждой подсказки PRESS SHUTTER сделайте один кадр. Завершение обозначено DONE 18. Файлы журналов находятся в MODS/LOGS.</p>
<p><b>CAL LUTS</b> для обычной съёмки открывает набор по текущему положению переключателя фото или видео. Стрелки ← → меняют страницу, ↑ ↓ выбирают профиль, OK применяет, MENU отменяет. После смены режима выберите профиль заново. Выбор временный. Для отключения выберите 00 OFF.</p>
<h2>Исходные замеры</h2><table><thead><tr><th>Профиль</th><th>JPEG</th><th>с</th><th>Фото</th><th>Видео</th></tr></thead><tbody id="tab"></tbody></table>
<p>В последних двух столбцах указано среднее абсолютное отклонение от исходного Z3D по каналам RGB в уровнях из 255. Для каждого режима цель рассчитана из его собственного OFF. Для NKC отдельного куба нет. Видеозапись показывает и влияние предыдущих состояний, поэтому расхождение характеризует весь отрезок.</p>
<p>Первые четыре фото после OFF сняты при ISO 140, остальные при ISO 125. Поправки к SUNSET и ARCTIC частично исключают общий сдвиг яркости. Для оценки отклика использована нейтральная шкала. В кривых сохранено монотонное возрастание. Для трёх профилей с заменой цвета листвы скорректирована также яркость по оттенку.</p>
<p>Цель — приблизить цвет к творческому кубу проекта. Монитор и экспозиция ограничивают точность. Сходство с физической плёнкой, абсолютную колориметрию и фактическое улучшение по этой съёмке подтвердить нельзя. Новый комплект требует проверки на камере.</p>
<footer>34 пары Z3D + D4P · 2 режима · <a href="measurements.csv">CSV с замерами</a> · <a href="Z50-XZ-CAL-v1.zip">Копия дополнений</a></footer></main>
<script>const R=DATA,$=i=>document.getElementById(i);let mode=17;
$('choice').innerHTML=R.slice(0,17).map((r,i)=>'<option value="'+i+'">'+r.name+'</option>').join('');
function show(){let j=+$('choice').value,r=R[mode+j];$('p').className=mode?'':'on';$('v').className=mode?'on':'';
$('title').textContent=r.name+' · '+r.stem+' · '+(mode?(r.i*3)+'–'+(r.i*3+3)+' с':'DSC_0'+(129+r.i)+'.JPG');
$('notice').textContent=({direct:'Поправка по замеру в этом режиме. Фактический результат новой версии ещё предстоит снять.',transfer:'Предварительная версия. На отрезке MOV есть риск остаточного оттенка. Коррекция перенесена из фото с учётом отклика видеотракта.',sdr:'Вместо '+r.original+' для теста создан самостоятельный SDR-профиль на RGB-кривых. Исходный NKC сохранён. Смена четырёх NKC в записи почти незаметна.'})[r.kind];
$('grid').innerHTML=[['off','Исходный OFF'],['observed','Измерено · '+r.original],['ref','Цель · исходный куб Z3D']].filter(([k])=>r[k]).map(([k,n])=>'<article><h3>'+n+'</h3><div>'+r[k].map((c,x)=>'<i style="background:'+c+'" title="'+(x+1)+' '+c+'"></i>').join('')+'</div></article>').join('');
$('extra').textContent='Изменение от OFF · '+r.change.toFixed(2)+' / 255'+(r.ref?'　Расхождение с целью · '+r.measured.toFixed(2)+' / 255':'');}
$('tab').innerHTML=R.slice(0,17).map((r,j)=>'<tr><td onclick="pick('+j+')">'+r.original+'</td><td>'+(129+r.i)+'</td><td>'+r.i*3+'</td><td>'+(r.measured?.toFixed(2)??'—')+'</td><td>'+(R[j+17].measured?.toFixed(2)??'—')+'</td></tr>').join('');
function pick(j){$('choice').value=j;show();$('choice').scrollIntoView({block:'center'})}
$('v').onclick=()=>{mode=17;show()};$('p').onclick=()=>{mode=0;show()};$('choice').onchange=show;$('choice').value=11;show();</script></html>"""
(D/'Z50-CAL.html').write_text(html.replace('DATA',json.dumps(d,ensure_ascii=False)),encoding='utf8')
print('report',len(d),len((D/'Z50-CAL.html').read_bytes()))

