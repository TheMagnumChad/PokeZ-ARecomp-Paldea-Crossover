"""XW: owned-copy adapter for the SV opening chain that creates the outdoor opening rows (Clavell, Nemona, the legend):
te-opening-rows. The chain's generators run unchanged; only their fixed stage folders are rebound (new file):
  oy      OY_door      oy-poco-door-01        the Poco door pair (PK reads it)
  nr      NR_house     nr-ek5-house-01        the full SV house over ek5-tf21 (reads the ek5 stage XW_house_owned binds)
  ok      QM_ok        qm-ok-ek5-open-01      OK_opening + QM text
  pk      QM_pk        qm-pk-poco-nemona-01   PK_poco (Nemona + Clavell outside) + QM text
  rf      RF_open      rf-open-01             (writes through QF_estate.stage; QF.STAGE is retargeted per step)
  rn/ru/si/su/te       rn-open-01..05         RN_open, RU_open, SI_open, SU_open, TE_open
Each step runs in its own process (every later module retargets QF.STAGE at import). The ek5 base comes from
XW_house_owned.modules (same importer choice: kn-03 only with XW_HOUSE_DU=kn03, as the sealed chain used the older one).
  XW_opening_owned.py stage STEP [--root DIR]   one stage (DIR: a scratch root; default: SV_SOURCE.workspace(private))
  XW_opening_owned.py compare [--keep] [--from STEP]   every step into D:/Games/Paldea/temp/xw/opening-owned (ek5 first,
                                                via XW_house_owned), hashes vs the reference stages; deleted after
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SCRATCH = Path(os.environ.get('XW_OPEN_SCRATCH', 'D:/Games/Paldea/temp/xw/opening-owned'))
STEPS = {  # step: (module, stage folder, module attribute that holds the stage)
    'nr': ('NR_house', 'nr-ek5-house-01'), 'ok': ('QM_ok', 'qm-ok-ek5-open-01'), 'oy': ('OY_door', 'oy-poco-door-01'), 'pk': ('QM_pk', 'qm-pk-poco-nemona-01'), 'rf': ('RF_open', 'rf-open-01'),
    'rn': ('RN_open', 'rn-open-01'), 'ru': ('RU_open', 'rn-open-02'), 'si': ('SI_open', 'rn-open-03'),
    'su': ('SU_open', 'rn-open-04'), 'te': ('TE_open', 'rn-open-05')}
HOLDERS = {'OY_door': 'oy', 'NR_house': 'nr', 'OK_opening': 'ok', 'PK_poco': 'pk', 'RF_open': 'rf', 'RN_open': 'rn',
           'RU_open': 'ru', 'SI_open': 'si', 'SU_open': 'su', 'TE_open': 'te'}


def load_open_patch(step):
    """XW_OPEN_PATCH: XW patches applied in memory to the chain units up to this step, in chain order (nothing on disk).
    '1' or 'player' = XW_open_player.patch, 'direct' = XW_open_direct.patch; comma-separated for both."""
    import types
    import XW_hfr_check as H
    names = {'1': 'XW_open_player.patch', 'player': 'XW_open_player.patch', 'direct': 'XW_open_direct.patch'}
    patches = [names[x] for x in os.environ['XW_OPEN_PATCH'].split(',')]
    units = [f'{STEPS[s][0]}.py' for s in list(STEPS)[:list(STEPS).index(step) + 1]]
    H.read_edits.__globals__['COMPOSED'] = (*H.COMPOSED, *(f'{m}.py' for m, _ in STEPS.values()))
    edits = [H.read_edits((HERE / p).read_bytes()) for p in patches]
    for unit in units:
        if not any(unit in e for e in edits):
            continue
        body = H.M.lf((HERE / unit).read_bytes())
        for e in edits:
            if unit in e:
                body = H.apply(body, e[unit])
        mod = types.ModuleType(unit[:-3])
        mod.__file__ = str(HERE / unit)
        sys.modules[unit[:-3]] = mod
        exec(compile(body, str(HERE / unit), 'exec'), mod.__dict__)


def stage(step, root=None):
    import XW_house_owned as H
    H.modules(root)                                       # ek5 bindings (FIX11 source, importer, ek5 stage folder)
    import importlib
    if os.environ.get('XW_OPEN_PATCH'):
        load_open_patch(step)
    mod = importlib.import_module(STEPS[step][0])
    import W6C_build as w
    if root is None and w.SV_SOURCE.game is None:
        raise SystemExit('fixture without --root would write the reference stages; give a scratch --root')
    where = (lambda name: root / name) if root else (lambda name: w.SV_SOURCE.workspace(PRIVATE) / name)
    for name, s in HOLDERS.items():
        if name in sys.modules:
            sys.modules[name].STAGE = where(STEPS[s][1])
    if 'QF_estate' in sys.modules:                        # (the RF..TE stages write through QF.stage)
        sys.modules['QF_estate'].STAGE = where(STEPS[step][1])
    out = mod.stage()
    return {'step': step, 'stage': str(where(STEPS[step][1])), 'summary': str(out)[:200]}


def files_of(stage_dir):
    doc = json.loads((stage_dir / 'manifest.json').read_bytes())
    files = doc.get('files', {})
    flat = {}
    if isinstance(files, dict):
        for k, v in files.items():
            if isinstance(v, dict) and 'sha256' in v:
                flat[k] = v['sha256']
            elif isinstance(v, dict):
                flat.update({f'{k}/{m}': e.get('sha256') for m, e in v.items() if isinstance(e, dict)})
    for name, tree in (doc.get('variants') or {}).items():
        if isinstance(tree, dict):
            for k, v in tree.items():
                if isinstance(v, dict) and 'sha256' in v:
                    flat[f'variants/{name}/{k}'] = v['sha256']
                elif isinstance(v, dict):
                    flat.update({f'variants/{name}/{k}/{m}': e.get('sha256') for m, e in v.items() if isinstance(e, dict)})
    return flat


def compare(keep=False, start=None, direct=False):
    env = dict(os.environ, PYTHONIOENCODING='utf-8', W6_TALK='tf21')
    if direct:  # (XW_open_direct.patch: the player route, nr ok oy pk te)
        env.update(OPEN_DIRECT='1', XW_OPEN_PATCH=','.join(filter(None, (os.environ.get('XW_OPEN_PATCH'), 'direct'))))
    out = {}
    if start is None:
        shutil.rmtree(SCRATCH, ignore_errors=True)
        t0 = time.monotonic()
        code = f"import XW_house_owned as H; from pathlib import Path; [H.stage(x, Path(r'{SCRATCH}')) for x in ('ek5', 'jy', 'ka', 'ma')]"
        r = subprocess.run([sys.executable, '-B', '-c', code], cwd=HERE, env=dict(env, EK5_LEGACY_HOLDER='1'),
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        out['ek5'] = {'rc': r.returncode, 'wall_s': round(time.monotonic() - t0, 1), 'tail': r.stderr[-300:]}
    steps = list(STEPS)[list(STEPS).index(start) if start else 0:]
    if direct:
        steps = [s for s in steps if s in ('nr', 'ok', 'oy', 'pk', 'te')]
    try:
        for step in steps:
            t0 = time.monotonic()
            r = subprocess.run([sys.executable, '-B', __file__, 'stage', step, '--root', str(SCRATCH)], cwd=HERE,
                               env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            name = STEPS[step][1]
            row = {'rc': r.returncode, 'wall_s': round(time.monotonic() - t0, 1)}
            if r.returncode == 0:
                mine, ref = files_of(SCRATCH / name), files_of(PRIVATE / name)
                diff = sorted(k for k in mine.keys() | ref.keys() if mine.get(k) != ref.get(k))
                row.update(files=len(mine), reference_files=len(ref), identical=not diff, differing=diff[:6],
                           differing_count=len(diff))
            else:
                row['error'] = (r.stdout + r.stderr).strip()[-500:]
                out[step] = row
                break
            out[step] = row
            print(json.dumps({step: {k: v for k, v in row.items() if k != 'differing'}}), flush=True)
    finally:
        if not keep:
            shutil.rmtree(SCRATCH, ignore_errors=True)
    print('XWRESULT ' + json.dumps(out))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['stage'] and len(a) >= 2:
        root = Path(a[a.index('--root') + 1]) if '--root' in a else None
        print(json.dumps(stage(a[1], root)))
    elif a[:1] == ['compare']:
        compare('--keep' in a, a[a.index('--from') + 1] if '--from' in a else None, '--direct' in a)
    else:
        raise SystemExit(__doc__)
