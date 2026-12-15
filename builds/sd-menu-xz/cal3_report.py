from cal3_data import *
import json
from html import escape
from html.parser import HTMLParser
rows=json.loads((U/'results.json').read_text())
assert len(rows)==17 and sum(r['changed'] for r in rows)==16
sources={'MOV172':'Видео 0172','MOV171':'Видео 0171','JPEG':'Фото и модель'}
def num(v):return f'{v:.2f}'.replace('.',',')
def grid(a,caption):
 vals=np.rint(a).clip(0,255).astype(int)
 cells=''.join(f'<i style="background:rgb({r},{g},{b})" title="Поле {j} · RGB {r} {g} {b}"></i>' for j,(r,g,b) in enumerate(vals,1))
 return f'<article>{caption}<div class="grid">{cells}</div></article>'
def panel(row):
 i=row['i']
 src=row['source']
 use=src=='MOV172'
 note='Участок этого ролика использован при расчёте.' if use else 'Участок исключён из расчёта из-за возможного влияния предыдущего стиля. Для сравнения показаны исходные замеры.'
 edit='Обновлён' if row['changed'] else 'Без изменений'
 error=num(row['video']) if use else '—'
 return f"""<details {'open' if i==1 else ''}><summary><b>{i:02d}　{escape(row['name'])}</b><span class="{'ok' if use else 'other'}">{sources[src]}</span><span>{edit}</span><strong>{error}</strong></summary>
 <section><p>DSC_0172.MOV · Переключение на {num(row['start'])} с. {note}</p>
 <div class="charts">{grid(F[0],'Исходный цвет · OFF')}{grid(F[i],'Запись до обновления')}{grid(E[i],'Цель · LUT на кадре OFF')}</div></section></details>"""
avg=np.mean([r['video'] for r in rows if r['source']=='MOV172'])
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Nikon Z 50 · Проверка 17 LUT</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1100px;padding:4vw 3vw 8vw;font:16px/1.5 system-ui;background:#111719;color:#eef3f3}header,.ok,a{color:#8ce0ce}header{letter-spacing:.14em;font-size:13px}h1{font-size:clamp(28px,4vw,48px);letter-spacing:-.035em;margin:15px 0}p{max-width:87ch;color:#c0cbce}h2{margin:36px 0 10px}summary,.labels{display:grid;grid-template-columns:2fr 1.2fr 1fr .5fr;align-items:center;gap:10px;padding:13px}summary{cursor:pointer;list-style:none;font-size:14px}summary:hover,details[open]{background:#1c282c}summary b:before{content:'＋ ';color:#83cabc}details[open] b:before{content:'− '}strong{text-align:right;font-variant-numeric:tabular-nums}details{border-top:1px solid #364044}.labels,article,section p{font-size:13px;color:#b8c8ce}.other{color:#ffc385}section{padding:0 15px 20px}.charts{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.grid{display:grid;gap:1px;grid-template-columns:repeat(16,1fr);margin-top:6px}i{aspect-ratio:1}footer{display:flex;flex-wrap:wrap;gap:22px;margin-top:30px}@media(max-width:690px){.charts{grid-template-columns:1fr}.labels{display:none}summary{grid-template-columns:1.7fr 1fr;font-size:12px;padding:10px 4px}strong:before{content:'MAE  '}strong{text-align:left}}
</style><header>NIKON Z 50　/　XZ　/　16.12.2026</header>
<h1>Цвет в фото и видео</h1>
<p>На карте сохранён OFF. Для обычной съёмки выберите стиль через Picture Control до начала записи. Камера запоминает выбор. Чтобы отключить обработку, выберите DISABLE 3D LUT.</p>
<h2>Что измерили до обновления</h2>
<p>В ролике DSC_0172.MOV (3840 × 2160, 25 к/с) видны все 17 смен цвета. На пяти участках есть признаки остаточного оттенка. Для трёх профилей взяли замеры из DSC_0171.MOV. Для SEA GLASS и AEROCHROME использовали фотосерию и расчётную модель. Фотосерия DSC_0151–0168 учтена для всех профилей.</p>
<p>В 12 пригодных отрезках последнего ролика среднее абсолютное отклонение RGB от целевого LUT составило """+num(avg)+""" уровня из 255. В каждом отрезке сравнивали медианы 144 полей через 1,05–2,70 с после переключения. Это сравнение с цифровой таблицей стиля. Точность имитации реальной плёнки оно не измеряет.</p>
<p>Нажмите на строку, чтобы сравнить поля. Прочерк означает, что участок 0172 исключён. Значения MAE относятся к записи до обновления.</p>
<div class="labels"><span>Профиль</span><span>Данные для видео</span><span>Профиль на SD</span><strong>MAE</strong></div>"""+''.join(map(panel,rows))+"""
<h2>Что проверили после записи на карту</h2>
<p>Контрольные суммы 39 файлов совпали со сборкой. Эмулятор проверил OFF и 17 стилей через Picture Control в фото и видео, а также сохранение PORTRA 400 и OFF после перезапуска. В отдельном тесте CAL VIDEO V5 повторная отправка цвета восстановила пять смоделированных сбоев. Реальную запись с обновлёнными файлами ещё не измеряли.</p>
<p>Архивы предназначены для уже установленной XZ. Для возврата прежних настроек цвета распакуйте архив отката в корень карты с заменой 17 файлов в MODS. Прошивка BIN в архивы не входит.</p>
<footer><a href="Z50-XZ-final.zip">Модули и профили XZ</a><a href="Z50-XZ-rollback.zip">Откат изменений</a><a href="samples.csv">Замеры 0172 · CSV</a></footer></html>"""
parser=HTMLParser()
parser.feed(page)
parser.close()
assert page.count('<details')==17 and page.count('<i style')==17*3*144
(U/'Z50-final.html').write_text(page,encoding='utf8')
print(len(page),num(avg))
