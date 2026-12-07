"""XT round 34: ONE spawn chain on the all-versions fixed encounters, with the town exemption and the Ditto hold.
Every job fits the 3600 s lint cap (BF_spec_lint); each reads exactly the labels the previous one writes.
  1. vt7-bj-allver-01                  (VT, queued)  -> w13/fixed-gifts-02-allver
  2. xt-wild-paldea-04h-prep           (VT9, queued) -> w5/ao-spawn-96-violet-compass, w5/wrlv-04-violet-compass-pw
  3. xt-wild-paldea-04h-build          (VT9, queued) -> xt-wild-paldea-04 (+ version gate)
  4. post      fixed-row town exemption on -04 (all-versions merge rows) -> -04x; Ditto hold (HOLD_SPECIES, default
               132) -> xt-wild-paldea-04d = THE wild layer; gates on -04d        (replaces XT_wild-05 / VT9's 05h)
  5. set1      VT9_wild04_split.set1 (first-area tiles on the all-versions gifts) -> xt-wild-paldea-04ts1, then hold
               -> -04ts1d; fails if a Ditto row is left                          (replaces XT_wild-set1 / set1h)
  6. town      XT_town_owned paldea + dlc on xt-wild-paldea-04d -> xt-town-o-*; exemption + hold on -06k2 ->
               xt-town-o-06k2d; gates on -06k2d (+ version on dkk2; dbk2 report-only)   (replaces XT_town-owned)
  7. world     XT_merge_world xt-world-02d (ao-merge-09) from xt-town-o-06k2d + dkk2 + dbk2; gates  (replaces XT_world-02)
  specs        write the four XT specs into D:/Games/Paldea/temp/xt/slot/
Gates (XT_wild06.gates): 14 exclusive lines > 0, held species 0 encount rows, every non-held BJ merge row at SV
species/form/level/position.
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BJ2 = PRIV / 'w13/fixed-gifts-02-allver'
PY = sys.executable
def check(cmd):
    r = subprocess.run([PY, '-B', *cmd], cwd=HERE)
    if r.returncode:
        sys.exit(r.returncode)


def post():
    import XT_fixed_exempt as X
    import XT_wild06 as W6
    assert (PRIV / 'xt-wild-paldea-04').is_dir(), 'run xt-wild-paldea-04h-build first'
    assert (BJ2 / 'compass-merge-rows.json').exists()
    X.BJ = BJ2 / 'compass-merge-rows.json'
    X.apply('xt-wild-paldea-04', 'xt-wild-paldea-04x')
    W6.hold('xt-wild-paldea-04x', 'xt-wild-paldea-04d')
    sys.exit(0 if W6.gates('xt-wild-paldea-04d', BJ2) else 1)


def set1():
    import VT9_wild04_split as V9
    import XT_wild06 as W6
    import XT_fixed_check as F
    V9.set1()                                        # Compass helper's re-point of XT_wild_tiles (one implementation)
    W6.hold('xt-wild-paldea-04ts1', 'xt-wild-paldea-04ts1d')
    bad = [e['id'] for e in F.tables('xt-wild-paldea-04ts1d')['encount'] if e['devNo'] in W6.HOLD]   # 132 not remapped
    print('set1 held-species rows left:', bad or 'none')
    sys.exit(1 if bad else 0)


def townfix(prefix):
    """Exemption + Ditto hold + gates on PREFIX-06k2 -> PREFIX-06k2d (also the install step's post-step)."""
    import XT_fixed_exempt as X
    import XT_wild06 as W6
    X.BJ = BJ2 / 'compass-merge-rows.json'
    X.apply(f'{prefix}-06k2', f'{prefix}-06k2x')
    W6.hold(f'{prefix}-06k2x', f'{prefix}-06k2d')
    return W6.gates(f'{prefix}-06k2d', BJ2)


def town(prefix='xt-town-o', wild='xt-wild-paldea-04d'):
    me = [PY, '-B', str(HERE / 'XT_town_owned.py')]
    for args in (['paldea', prefix, wild], ['dlc', 'kitakami', prefix], ['dlc', 'blueberry', prefix]):
        subprocess.run(me + args, check=True, cwd=HERE)
    ok = townfix(prefix)
    check(['XT_version_check.py', f'{prefix}-dkk2'])
    r = subprocess.run([PY, '-B', 'XT_version_check.py', f'{prefix}-dbk2'], cwd=HERE)
    print('blueberry', 'pass' if not r.returncode else 'FAILS (report-only: Alolan Vulpix/Sandshrew have no model)')
    sys.exit(0 if ok else 1)


def world():
    import XT_wild06 as W6
    check(['XT_merge_world.py', 'build', 'xt-world-02d', 'ao-merge-09', 'xt-town-o-06k2d', 'xt-town-o-dkk2', 'xt-town-o-dbk2'])
    sys.exit(0 if W6.gates('xt-world-02d', BJ2) else 1)


JOBS = [('XT_wild-04d', 'xt-wild-paldea-04d', 'post', 1800,
         'fixed-row town exemption on xt-wild-paldea-04 (built by xt-wild-paldea-04h-build on the all-versions gifts) -> '
         '-04x, Ditto hold (HOLD_SPECIES=132, lead ruling 2026-12-04) -> xt-wild-paldea-04d (THE wild layer); gates on -04d: '
         '14 exclusive lines > 0, no Ditto rows, every non-held all-versions fixed row at SV species/level/position. '
         'Replaces XT_wild-05 and VT9 XT_wild-05h. Run after xt-wild-paldea-04h-build.'),
        ('XT_wild-set1d', 'xt-wild-set1d', 'set1', 1800,
         'first-area tiles 04_01 05_01 through VT9_wild04_split.set1 (all-versions gifts) -> w5/ao-spawn-98-violet-compass, '
         'w5/wrlv-04ts1-violet-compass-pw, xt-wild-paldea-04ts1 (timing printed), then Ditto hold -> xt-wild-paldea-04ts1d '
         '(Set 1 layer); fails if a Ditto row is left; version check report-only. Replaces XT_wild-set1 and VT9 '
         'XT_wild-set1h. Run after vt7-bj-allver-01.'),
        ('XT_town-owned-d', 'xt-town-od', 'town', 3600,
         'town chain (owned-copy adapter) on xt-wild-paldea-04d -> xt-town-o-03/05/05s/05n/06b/06k2 + -dk/-dkk2/-db/-dbk2 '
         '(DLC river rule), then exemption + Ditto hold on -06k2 -> xt-town-o-06k2d; gates on -06k2d, version on dkk2, '
         'Blueberry report-only. Rewrites temp/xt city2/pool intermediates. Run after xt-wild-paldea-04p.'),
        ('XT_world-02d', 'xt-world-02d', 'world', 1800,
         'xt-town-o-06k2d + xt-town-o-dkk2 + xt-town-o-dbk2 -> xt-world-02d (AO_merge_tables ao-merge-09 + zone merge + '
         'scene union); gates on the result. Run after xt-town-od.')]


def specs():
    out = []
    for name, label, cmd, t, purpose in JOBS:
        p = Path(f'D:/Games/Paldea/temp/xt/slot/{name}-spec.json')
        assert not p.exists(), p
        p.write_text(json.dumps({'label': label, 'purpose': f'XT round 34 chain (static, no game launch): {purpose} New folders only.',
                                 'cwd': HERE.as_posix(), 'timeout_seconds': t,
                                 'command': [PY.replace('\\', '/'), '-B', 'XT_chain34.py', cmd],
                                 'env': {'PYTHONIOENCODING': 'utf-8', 'HOLD_SPECIES': '132'}}, indent=1))
        out.append(str(p))
    print('\n'.join(out))


if __name__ == '__main__':
    {'post': post, 'set1': set1, 'townfix': lambda: sys.exit(0 if townfix(sys.argv[2]) else 1), 'town': town, 'world': world, 'specs': specs}[sys.argv[1]]()
