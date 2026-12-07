"""QM: run an EK5-family stage builder (GC_stage.py, JY_stage.py, ...) with the QM text builds installed. Static only.

  QM_run.py <builder.py> [builder args]      e.g.  GC_SUFFIX=-qm1 QM_run.py GC_stage.py --stage --tf21
Installs QM_text on EK5_stage.Bank / W25_gym_tests.Bank / DT_town_npcs.message_files, then runs the builder as __main__.
QM_W25=1 / QM_DT=1 also patch the W25 gym bank / DT_town_npcs.message_files (DT releases take a fresh release label as arg;
set QM_ALLOW_NO_SUFFIX=1 for those). The builder's own suffix env (GC_SUFFIX / JY_SUFFIX) picks the new stage name: never run it without one (sealed names refuse anyway).
"""
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
script = HERE / sys.argv[1]
sys.argv = [str(script)] + sys.argv[2:]          # EK5_stage reads --tf21/--tf22 from argv at import
if not any(os.environ.get(k) for k in ('GC_SUFFIX', 'JY_SUFFIX', 'QM_ALLOW_NO_SUFFIX')):
    raise SystemExit('QM_run: set GC_SUFFIX / JY_SUFFIX (new stage name) first')

import EK5_stage  # noqa: E402
import QM_text  # noqa: E402

PATCHES = [QM_text.install_ek5(EK5_stage)]
if os.environ.get('QM_W25') == '1':
    import W25_gym_tests
    PATCHES.append(QM_text.install_w25(W25_gym_tests))
if os.environ.get('QM_DT') == '1':
    import DT_town_npcs
    PATCHES.append(QM_text.install_dt(DT_town_npcs))
runpy.run_path(str(script), run_name='__main__')
