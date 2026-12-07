"""VT14: VT7_league_registry under the pre-battle-call twin vt14-league-delta-pbc1 (VT7's file is not edited).

Same layer, rule and retirement of w6t-league-02-tf7 as VT7; only the name/roots/patches and the plan/backup paths
change. Use INSTEAD of `VT7_league_registry.py` at the gap (never both: they would register two League layers).

  python -B VT14_league_registry.py plan | apply | verify | rollback
  then: python -B VT6_ingest_one.py vt14-league-delta-pbc1, then verify
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VT7_league_registry as R  # noqa: E402

R.NAME = 'vt14-league-delta-pbc1'
R.LAYER = {**R.LAYER, 'roots': [f'{R.NAME}/romfs'], 'patches': f'{R.NAME}/vxpatch',
           'note': 'VT14: vt7-league-delta-01 + the stock pre-battle call on its 14 League talk rows (Fix 21); '
                   'replaces w6t-league-02-tf7'}
R.GEN = Path('D:/Games/Paldea/temp/vt/VX_candidates-vt14-league.json')
R.BACKUP = Path('D:/Games/Paldea/temp/vt/VX_candidates.before-vt14-league.json')

if __name__ == '__main__':
    {'plan': R.plan, 'apply': R.apply, 'verify': R.verify, 'rollback': R.rollback}.get(
        (sys.argv[1:2] or [''])[0], lambda: print(__doc__))()
