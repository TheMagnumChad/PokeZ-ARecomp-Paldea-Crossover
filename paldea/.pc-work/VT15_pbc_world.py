"""VT15: the "pbc1 world": the stock -tf22 stack with every stage that has a call-less trigger replaced by its
pre-battle-call rebuild. Import and call activate() BEFORE any generator or runner; no generator file is edited.

Why it works: every family on top of W6T (DK League, DW League-02, W25 r/r2/fr, glaseado, PG, ET-combined, OZ/PM)
adds its talk battles through W6C_build.build_map_talk, which (after the gap patch) wraps them for W6_TALK=tf22.
Everything else they carry comes from their inputs. So rebuilding them on the W6T -pbc1 stage, with new output roots,
gives stages whose only change is the call. Generators find their inputs and outputs through module constants,
re-pointed here:

  W6T_trainers   OUT/OVERLAY/ROMFS -> private/w6t-03-t1-f3-r2-tf22-pbc1 (VT14_pbc_shim.rebind: refuses if absent
                 or its trigger is not VT13's expected hash)
  DK_league      ROOT -> private/chatgpt/FR/DK-pbc1, STAGES -> .../release/w6t-league-01-tf22
  DW_league      STAGES -> private/chatgpt/FR/DK-pbc1/release/w6t-league-02-tf22
  W25_gym_tests  ROOT -> private/w25-pbc1 (r/, and the b2 hook root fr/ below it)
  PG_progression ROOT -> private/chatgpt/FR/PG-pbc1
  ET-combined    stays at private/chatgpt/ET/r1-tf22: that folder no longer exists (the old one is gone), and
                 W25_run, OZ_run and ET_replay hard-code it. The ET build step refuses if it exists.
  OZ/PM          OUT -> private/chatgpt/OZ/oz-ap-tf22-pbc1, oz-ap2-tf22-pbc1 (controls name the OZ stage)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
FLAGS = ['--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']
W6T_STAGE = 'w6t-03-t1-f3-r2-tf22'
DK_ROOT = PRIVATE / 'chatgpt/FR/DK-pbc1'
W25_ROOT = PRIVATE / 'w25-pbc1'
PG_ROOT = PRIVATE / 'chatgpt/FR/PG-pbc1'
ET_ROOT = PRIVATE / 'chatgpt/ET/r1-tf22'
OZ_OUT = {'OZ_stage': PRIVATE / 'chatgpt/OZ/oz-ap-tf22-pbc1', 'PM_stage': PRIVATE / 'chatgpt/OZ/oz-ap2-tf22-pbc1'}
RD_ROOT = PRIVATE / 'rd-text-pbc1'
OLD = {'dk01': PRIVATE / 'chatgpt/FR/DK/release/w6t-league-01-tf22/stock',
       'dk02': PRIVATE / 'chatgpt/FR/DK/release/w6t-league-02-tf22/stock',
       'w25': PRIVATE / 'w25', 'oz': PRIVATE / 'chatgpt/OZ'}
_active = False


def activate(require_pbc1=True):
    """Import the generator modules with the tf22 flags and re-point them. Idempotent. Raises SystemExit if the
    W6T -pbc1 stage is missing or wrong (nothing is ever built or run on the old stage)."""
    global _active
    if _active:
        return
    saved = sys.argv
    sys.argv = [saved[0], *FLAGS]
    os.environ['W6_TALK'] = 'tf22'
    os.environ.setdefault('BX_SV_FIXTURE', '1')
    try:
        import W6T_trainers as w
        if w.OUT.name != W6T_STAGE:
            raise SystemExit(f'REFUSED: tf22 flags selected {w.OUT.name}, not {W6T_STAGE}')
        if require_pbc1:
            import VT14_pbc_shim
            VT14_pbc_shim.rebind()
        else:                                       # `plan` only: paths, no build or run
            w.OUT = w.OUT.with_name(w.OUT.name + '-pbc1')
            w.OVERLAY = w.OUT / 'overlay'
            w.ROMFS = w.OVERLAY / 'mods' / w.MOD / 'romfs'
        import DK_league as dk
        dk.ROOT = DK_ROOT
        dk.STAGES = DK_ROOT / 'release' / dk.RELEASE
        import DW_league as dw
        dw.STAGES = DK_ROOT / 'release' / dw.RELEASE
        import W25_gym_tests as g
        g.ROOT = W25_ROOT
        import PG_progression as pg
        pg.ROOT = PG_ROOT
    finally:
        sys.argv = saved
    _active = True


def oz(module_name):
    """OZ_stage / PM_stage with their output re-pointed (stage name inside the manifest unchanged)."""
    activate()
    saved = sys.argv
    import importlib
    mod = importlib.import_module(module_name)       # OZ_stage sets the tf22 argv itself; W6T is already rebound
    sys.argv = saved
    mod.OUT = OZ_OUT[module_name]
    return mod


def describe():
    import W6T_trainers as w, DK_league as dk, DW_league as dw, W25_gym_tests as g, PG_progression as pg
    return {'w6t': str(w.OUT), 'dk01': str(dk.STAGES), 'dk02': str(dw.STAGES), 'w25': str(g.ROOT),
            'pg': str(pg.ROOT), 'et': str(ET_ROOT), **{k: str(v) for k, v in OZ_OUT.items()}, 'rd': str(RD_ROOT)}
