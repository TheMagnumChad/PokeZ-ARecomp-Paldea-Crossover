"""XT round 5: Lumiose night regression guard vhn-95ln (static; nothing launches).
Seed xt-lum-1910-01 = vq-bis-b-01 (area t1) with the field clock at 19:10; no travel (title A only), so the player
stays in Lumiose and crosses 20:00 at ~f5300 (clock runs ~60 f per game minute after the ~f2300 load; inferred).
Mounts every XT layer that a Paldea run would carry (xt-daynight-03|sv, xt-glow-01, xt-wild-poco-01, xt-qa-row-01)
to show they leave Lumiose stock: the stock Battle Zone / Royale start presentation at 20:00, stock Lumiose night
light, and no "[qa-bc] gate" line. Usage: XT_lumiose_guard.py seed | spec
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_daynight as X  # noqa: E402

SEED = ('xt-lum-1910-01', 19 * 3600 + 10 * 60)
LAYERS = ('xt-daynight-03/xt-daynight-03.json|sv', 'xt-glow-01/xt-glow-01.json', 'xt-wild-poco-01/xt-wild-poco-01.json',
          'xt-qa-row-01/xt-qa-row-01.json')


def seed():
    name, seconds = SEED
    d = X.SEEDS / name
    assert not d.exists(), f'{name} exists'
    raw = (X.SEEDS / X.BASE_SEED / 'save/save_0/main').read_bytes()
    body = X.retime(raw, seconds)
    (d / 'save/save_0').mkdir(parents=True)
    for f in ('main', 'backup'):
        (d / 'save/save_0' / f).write_bytes(body)
    (d / 'receipt.json').write_text(json.dumps({
        'kind': 'user_supplied_za_save', 'source_archive_unchanged': True, 'size': len(body),
        'main_sha256': X.sha(body), 'fixture': f'XT: {X.BASE_SEED} with field clock 0x7b70da66 = {seconds} s '
        f'({seconds / 3600:.3f} h), re-signed; nothing else changed; backup = main'}, indent=1))
    print(name, X.sha(body)[:12])


def spec():
    import LEAD_clone_vh as C
    lab = 'vhn-95ln'
    assert not (C.VH / f'{lab}-spec.json').exists() and not (X.PRIVATE / 'unified-za-qa' / lab).exists() \
        and not (X.PRIVATE / 'runs' / lab).exists(), f'{lab} used'
    sp = Path(C.clone('73t4', '95ln', 'XT5 Lumiose night guard: all XT layers mounted, no travel; expect stock 20:00 '
                      'Royale/Battle Zone start (~f5300) and stock night light, no [qa-bc] gate line.',
                      add=LAYERS, env={'VH_SEED': SEED[0]}))
    s = json.loads(sp.read_text())
    pp = Path(s['command'][-1])
    plan = json.loads(pp.read_text())
    plan.update(input='900:A:10', capture_frames=[2330] + list(range(4200, 9001, 120)) + [12000, 16000, 17100],
                supplied_save_seed=SEED[0])
    pp.write_text(json.dumps(plan))
    print(sp.as_posix())


if __name__ == '__main__':
    {'seed': seed, 'spec': spec}[sys.argv[1]]()
