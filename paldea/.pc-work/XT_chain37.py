"""XT round 37: Area Zero joins the one wild layer.
  az        VT8 Compass projection (VT8_az_spawns stage, if not staged for this copy) -> XT_az_native build:
            xt-wild-az-01-f10 / -f05 (custom paradox factor 1.0 / 0.5) + xt-wild-az-01a (landing arrival cut)
  world     after XT_world-02dc: XT_merge_world xt-world-02dc + xt-wild-az-01-fNN -> xt-world-03-f10 (ao-merge-10)
            and xt-world-03-f05 (ao-merge-11); gates on each: round-34 gates, custom-spawn check (Mosslax/Decorator
            exact 1/200), Area Zero paradox gates. Mount ONE of the two (owner's choice; f10 is the default).
  slotspec  D:/Games/Paldea/temp/xt/slot/XT_world-03-spec.json
Order: ... XT_world-02d -> XT_world-02dc -> XT_world-03 (this; runs 'az' itself when the layers are absent).
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
PY = sys.executable
FACTORS = {'f10': 'ao-merge-10', 'f05': 'ao-merge-11'}


def run(*cmd):
    return subprocess.run([PY, '-B', *cmd], cwd=HERE).returncode == 0


def az():
    import os
    import VT8_az_spawns as V8
    from sv_source import fixture_or_selected
    from UF_doors import oy
    src = fixture_or_selected().workspace(oy.PRIVATE) / V8.LABEL       # where VT8 stages for this game copy
    os.environ['XT_AZ_SRC'] = str(src)
    if not (src / 'projection.json').exists():
        assert run('VT8_az_spawns.py', 'stage'), 'VT8 stage failed'
    if all((PRIV / f'xt-wild-az-01-{k}').exists() for k in FACTORS):
        return all(run('XT_az_native.py', 'gates', f'xt-wild-az-01-{k}') for k in FACTORS)
    return run('XT_az_native.py', 'build', '1.0', '0.5')


def world():
    import XT_custom_spawns as C
    import XT_wild06 as W6
    assert (PRIV / 'xt-world-02dc').is_dir(), 'run XT_world-02dc first'
    ok = az()
    for k, rev in FACTORS.items():
        out = f'xt-world-03-{k}'
        ok &= run('XT_merge_world.py', 'build', out, rev, 'xt-world-02dc', f'xt-wild-az-01-{k}')
        r = C.check(out)
        ok &= all(r[x]['worst_abs_error'] is not None and r[x]['worst_abs_error'] < 1e-12 for x in ('mosslax', 'decorator'))
        ok &= W6.gates(out, PRIV / 'w13/fixed-gifts-02-allver')
        ok &= run('XT_az_native.py', 'gates', out)
    sys.exit(0 if ok else 1)


def slotspec():
    p = Path('D:/Games/Paldea/temp/xt/slot/XT_world-03-spec.json')
    assert not p.exists(), p
    p.write_text(json.dumps({'label': 'xt-world-03',
        'purpose': 'XT round 37 (static, no game launch; run after xt-world-02dc): native Area Zero wild layer '
                   '(VT8 Compass projection, 28,077 points; 881-883 at factor 1.0 and 0.5; Perrin-gated rows held until '
                   'W7 registers Compass_PERRINPARADOX) merged into the world: xt-world-02dc + xt-wild-az-01-f10 -> '
                   'xt-world-03-f10, + -f05 -> xt-world-03-f05; gates + custom-spawn check + Area Zero paradox gates on '
                   'both. Mount one (f10 default). New folders only.',
        'cwd': HERE.as_posix(), 'timeout_seconds': 3600,
        'command': [PY.replace('\\', '/'), '-B', 'XT_chain37.py', 'world'],
        'env': {'PYTHONIOENCODING': 'utf-8', 'HOLD_SPECIES': '132'}}, indent=1))
    print(p)


if __name__ == '__main__':
    {'az': lambda: sys.exit(0 if az() else 1), 'world': world, 'slotspec': slotspec}[sys.argv[1]]()
