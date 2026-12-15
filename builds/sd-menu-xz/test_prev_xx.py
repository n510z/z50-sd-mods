from pathlib import Path
import sys
src=Path('test_card_settings.py').read_text()
src=src.replace("assert '--sd' in sys.argv","sd=Path('E:/')")
src=src[:src.index('if old:\n') if 'if old:\n' in src else src.index('if old and not prior:')]
src=src.replace("if staged:m.files","if True:m.files")
exec(src)
assert not keys and 'XZ FIRMWARE REQUIRED' in osd and 'ACTIVE XX / INSTALL XZ' in log
