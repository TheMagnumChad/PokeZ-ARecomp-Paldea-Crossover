"""VT15: run a queued tf22 runner inside the pbc1 world (VT15_pbc_world): no runner is edited.

  VT15_pbc_run.py SCRIPT.py [the script's own arguments]     (SCRIPT = W25_run, W25b_run, W25_glaseado, DK_run,
                                                              OZ_run, PS_run, ET_replay, or RD_w25_text + its runner)
activate() imports W6T/DK/DW/W25/PG with the tf22 flags and re-points them to the -pbc1 stages (refusing if the W6T
twin is absent or wrong); the script then runs as __main__ exactly as its spec ran it. Runners reach stages through
those modules (g.stage_root, dk.STAGES, DW release, w.ROMFS), the control's own names (OZ stage, W24 -sv stage) or the
ET path, which the chain rebuilt at its own name. The twin control's pins (w25_sha256, league_sha256, pg_sha256, RD
text) are the rebuilt stages', so a run on any old stage fails its own identity checks instead of passing silently.
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VT15_pbc_world as world  # noqa: E402

if __name__ == '__main__':
    script, *args = sys.argv[1:]
    world.activate()
    sys.argv = [script, *args]
    runpy.run_path(script, run_name='__main__')
