"""XT round 2: seed xt-eve-1755-01 + specs vhn-92* (Violet light layer, glow layer, Poco spawn noon/19:30). Static.
Usage: XT_specs2.py seed | specs
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_daynight as X  # noqa: E402

EVE = ('xt-eve-1755-01', 17 * 3600 + 55 * 60)      # arrival ~19:30 (seed + 95 min), 20:00 at ~f10700
# Camera pan after arrival: 8 right-stick steps, capture 80 f after each; repeated after 20:00.
PANS = [9600 + 300 * k for k in range(8)] + [13200 + 300 * k for k in range(8)]
PAN_INPUT = X.PALDEA_INPUT + ''.join(f',{t}:RSTICK_RIGHT:40' for t in PANS)
PAN_CAPS = [3100, 8900, 9400] + [t + 80 for t in PANS] + [17100]


def seed():
    name, seconds = EVE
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


def specs():
    import LEAD_clone_vh as C
    light = 'xt-daynight-02/xt-daynight-02.json|light'
    gihue = 'xt-daynight-02/xt-daynight-02.json|light-gihue'
    glow = 'xt-glow-01/xt-glow-01.json'
    noon_caps = [3100, 8900, 9600, 10800, 12000, 14400, 16800]
    arms = (
        ('92ln', 'xt-noon-1030-01', X.PALDEA_INPUT, noon_caps, (light,),
         'XT2 Violet light (BC5 sky + Violet fog + Violet GI level, neutral hue) at ~12:05-14:00. Compare 91xn.'),
        ('92le', 'xt-dusk-1735-01', X.PALDEA_INPUT, X.CROSS, (light,),
         'XT2 Violet light across dusk 19:10-21:00 (Violet dusk keys 18-19.25 then night). Compare 91xe.'),
        ('92lh', 'xt-dusk-1735-01', X.PALDEA_INPUT, X.CROSS, (gihue,),
         'XT2 Violet light with Violet GI hue (blue ambient) across dusk: navy-sand comparison arm.'),
        ('92gn', 'xt-noon-1030-01', PAN_INPUT, PAN_CAPS, (glow,),
         'XT2 glow + Poco spawns at noon (~12:05-14:40): camera pans; house02 stained glass dark (Violet 0 from '
         '08:00-18:00); spawns = Violet all-day rows only (Poco has no phase-restricted rows).'),
        ('92gv', EVE[0], PAN_INPUT, PAN_CAPS, (glow,),
         'XT2 glow + Poco spawns at ~19:30 -> 20:00 (~f10700) -> ~21:40: house02 glass lit 4.0 (Violet curve), '
         'same all-day species still spawning after 20:00.'),
    )
    out = []
    for dst, seed_name, inp, caps, add, purpose in arms:
        lab = f'vhn-{dst}'
        assert not (C.VH / f'{lab}-spec.json').exists() and not (X.PRIVATE / 'unified-za-qa' / lab).exists() \
            and not (X.PRIVATE / 'runs' / lab).exists(), f'{lab} used'
        sp = Path(C.clone('73t4', dst, purpose, add=add, env={'VH_SEED': seed_name}))
        s = json.loads(sp.read_text())
        pp = Path(s['command'][-1])
        plan = json.loads(pp.read_text())
        plan.update(input=inp, capture_frames=caps, supplied_save_seed=seed_name)
        pp.write_text(json.dumps(plan))
        out.append(sp.as_posix())
    Path('D:/Games/Paldea/temp/xt-new-specs2.txt').write_text('\n'.join(out) + '\n')
    print('\n'.join(out))


if __name__ == '__main__':
    {'seed': seed, 'specs': specs}[sys.argv[1]]()
