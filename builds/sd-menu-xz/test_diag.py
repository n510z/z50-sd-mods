from pathlib import Path
src=Path('test_batch.py').read_text()
src=src.replace(" m.files[FOLDER+'DSC_0122.JPG']",r""" m.files[r'A:\MODS\APPS\LUTTEST.NKA']=(D/'diag2/LUTTEST.NKA').read_bytes()
 m.files[FOLDER+'DSC_0122.JPG']""")
src=src.replace(" if case=='old':m.word(0x11e1fb9c,0)",""" if case=='old':m.word(0x11e1fb9c,0x32205958)
 if case=='missing':del m.files[r'A:\\MODS\\LUTS\\LUT07.Z3D']""")
src=src.replace("  if menu and not keys",'''  if m.waits[-1]==50 and 'AUTO LUT' in m.text(5):
   m.feedback=(m.text(6),m.text(7))
   return
  if menu and not keys''')
src=src.replace(" if case in ('old','video'):assert not keys",""" assert m.osd()==m.camera_picture
 if case in ('old','video','missing'):
  assert not keys
  assert {'old':'XZ FIRMWARE REQUIRED','video':'SET DIAL TO PHOTO','missing':'MISSING LUT OR OFF'}[case] in m.feedback[0],m.feedback
  if case=='old':assert 'ACTIVE XY / INSTALL XZ' in log
  print('diagnostic',m.feedback)
 elif case=='ok' and 'DONE 18' not in m.feedback[0]:raise AssertionError(m.feedback)""")
src=src.replace("'cancel','video','old'","'cancel','video','old','missing'").replace("sd/'MODS/APPS/LUTTEST.NKA'","D/'diag2/LUTTEST.NKA'").replace("else 'report/batch.json'","else 'report/diag2.json'")
exec(compile(src,'diag_test','exec'))

