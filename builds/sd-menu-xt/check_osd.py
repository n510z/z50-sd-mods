from pathlib import Path
exec(Path('test_t.py').read_text().split('def xq_camera_phase')[0])
import osd
print(osd.run(rig,tools,rows,physical))
