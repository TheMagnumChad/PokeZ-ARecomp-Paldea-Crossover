"""XT round 7 specs (static; nothing launches). Clone source: VQ's vhn-96pa on base vhn-g-c2cea37ef2 (90r env).

  XT_specs7.py wg            vhn-94wg: groups proof = 94hd with xt-wild-poco-02 (Violet band groups) instead of -01
  XT_specs7.py bc7 [--dry]   the BC7-host rerun set, fresh labels 97*; run ONLY when the BC7 host label exists
                             (the runner pins its host: point it at the BC7 label first, as VX/VQ do for new hosts)
BC7 set (every run whose pass depends on a settled p1_* epoch after map travel):
  vhn-97xd / 97xa   dusk / dawn gate proof (was 91xd/91xa): no Royale cutscene, "[qa-bc] area", "[qa-bc] gate <f> <ep> 25|26"
  vhn-97se / 97ne   xt-daynight-03 sv / sv-night across 20:00 (was 93se/93ne): continuous light + no cutscene
  vhn-97rn          forced rain (was 94rn): RW picks only on a settled epoch (RW_weather.c:141)
  vhn-97ln          Lumiose night guard (was 95ln): proves BC7 leaves Lumiose stock
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_daynight as X  # noqa: E402
import XT_specs2 as X2  # noqa: E402
import XT_pending as XP  # noqa: E402
import XT_lumiose_guard as LG  # noqa: E402

BASE = '96pa'
SV, NIGHT = 'xt-daynight-03/xt-daynight-03.json|sv', 'xt-daynight-03/xt-daynight-03.json|sv-night'
WILD2 = 'xt-wild-poco-02/xt-wild-poco-02.json'
LOTTERY = {'LARECOMP_W5R_ZONE_LOTTERY': '1', 'LARECOMP_SM_PICK_TRACE': '1'}


def arms_wg():
    return [('94wg', 'xt-noon-1030-01', XP.travel(XP.QA_DOWNS) + XP.PANS, X2.PAN_CAPS, (SV, WILD2, XP.QA_ROW), LOTTERY,
             'XT7 Violet groups on the Poco Hill QA landing at noon (xt-wild-poco-02): Starly 2-3, Fletchling 2-3, '
             'Pawmo with 1-2 Pawmi, Skiploom with Hoppip; compare 94hd (singles).')]


def arms_bc7():
    rain = XP.rain_env()
    return [
        ('97xd', 'xt-dusk-1735-01', X.PALDEA_INPUT, X.CROSS, (), {}, 'XT BC7 dusk gate proof (rerun of 91xd).'),
        ('97xa', 'xt-dawn-0135-01', X.PALDEA_INPUT, X.CROSS, (), {}, 'XT BC7 dawn gate proof (rerun of 91xa).'),
        ('97se', 'xt-dusk-1735-01', X.PALDEA_INPUT, X.CROSS, (SV,), {}, 'XT BC7 sv light across dusk (rerun of 93se).'),
        ('97ne', X2.EVE[0], X2.PAN_INPUT, X2.PAN_CAPS, (NIGHT,), {}, 'XT BC7 sv-night 19:30->21:40 (rerun of 93ne).'),
        ('97rn', 'xt-noon-1030-01', X.PALDEA_INPUT + XP.PANS, X2.PAN_CAPS, ('xt-rain-01/xt-rain-01.json|light',), rain,
         'XT BC7 forced rain (rerun of 94rn): [rw] pick ... 2 and [rw] blend ... 2.'),
        ('97ln', LG.SEED[0], '900:A:10', [2330] + list(range(4200, 9001, 120)) + [12000, 16000, 17100], LG.LAYERS, {},
         'XT BC7 Lumiose night guard (rerun of 95ln): stock 20:00 Battle Zone start, no [qa-bc] gate line.'),
    ]


def make(arms, dry):
    import LEAD_clone_vh as C
    out = []
    for dst, seed, inp, caps, add, env, purpose in arms:
        lab = f'vhn-{dst}'
        assert not (C.VH / f'{lab}-spec.json').exists() and not (X.PRIVATE / 'unified-za-qa' / lab).exists() \
            and not (X.PRIVATE / 'runs' / lab).exists(), f'{lab} used'
        assert (X.SEEDS / seed / 'receipt.json').is_file(), seed
        for a in add:
            assert (X.PRIVATE / a.split('|')[0]).is_file(), a
        if dry:
            print(lab, seed, len(caps), 'captures', add, sorted(env))
            continue
        sp = Path(C.clone(BASE, dst, purpose, add=add, env=dict(env, VH_SEED=seed, LARECOMP_LOG_PACE=None)))
        s = json.loads(sp.read_text())
        pp = Path(s['command'][-1])
        plan = json.loads(pp.read_text())
        plan.update(input=inp, capture_frames=caps, supplied_save_seed=seed)
        pp.write_text(json.dumps(plan))
        out.append(sp.as_posix())
        print(sp.as_posix())
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['wg']:
        make(arms_wg(), False)
    elif a[:1] == ['bc7']:
        make(arms_bc7(), '--dry' in a)
    else:
        raise SystemExit(__doc__)
