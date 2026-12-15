from pathlib import Path
p=Path('../10-Z50-EXPERIMENTS-MEMORY-RU.md')
b=p.read_bytes()
nl=b'\r\n' if b'\r\n' in b[:300] else b'\n'
line='**15.12.2026. [Передача после WY, физическая камера, DSC_0022 и трассы меню](26-Z50-WY-HANDOFF-RU.md)**. На Z50 V2.60 со слов владельца установлена WY и выбран IR. Точный BIN и D4P на устройстве не считаны. Во время REC и после STOP розовеют блик и стена, корпус бутылки остаётся почти серым. Требуется избирательное изменение зелёного. В Unicorn WY сразу после OK изменено 0 из 384 слов HS, после разреженного обновления 0 или 356 в зависимости от предварительного сканирования. На входе два разбора каталога. WZ пока не собрана.'.encode()
if b'26-Z50-WY-HANDOFF-RU.md' not in b:
 i=b.index(nl)+len(nl)
 p.write_bytes(b[:i]+nl+line+nl+b[i:])
assert b'26-Z50-WY-HANDOFF-RU.md' in p.read_bytes()
