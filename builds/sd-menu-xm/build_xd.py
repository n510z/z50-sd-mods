# Shim: run the XD helper scripts (lab, qemu, tests) against EG1630XM.
import importlib.util
from pathlib import Path
_xd=Path(__file__).resolve().parent.parent/'sd-menu-xd'/'build_xd.py'
_spec=importlib.util.spec_from_file_location('_build_xd_original',_xd)
_m=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
globals().update({k:v for k,v in vars(_m).items() if not k.startswith('__')})
HERE=Path(__file__).resolve().parent
FW=HERE/'out/EG1630XM.BIN'

