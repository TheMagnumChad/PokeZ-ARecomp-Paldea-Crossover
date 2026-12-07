"""OO: battle specs for the SV League actors with their W24 REV 04 model and tf22 trainer name (static; writes plans/specs).

Routes are copied, not invented:
  * oo-k01  = D:/Games/Paldea/temp/lf2/lf2-10 (the tf22 Katy DK_run route, League release 02) wrapped in w24_sv_ingredient
              with the new stage w6t-league-02-tf22-stock-oosvg. Same input, captures, stop, env.
  * oo-s01..oo-s14 = W25_run.control() (Tulip c01 'Katy route': four facing taps, battle 3400, re-talk, save) at each
              League actor on the W25 qa-open field stage -tf22, wrapped with w25-qaopen-field-tf22-oosvg. Chained saves:
              DK admission needs i other badges for gym i, all 8 for the E4, the four E4 wins for Geeta, and the E4 + Geeta
              for Nemona, so each spec seeds from the previous label's save (oo-s01 from the Lumiose seed).

    python -B OO_specs.py [--lint]     write plans/specs, list them in D:/Games/Paldea/temp/oo-new-specs.txt
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_flags = [a for a in sys.argv[1:] if a == '--lint']
sys.argv = [sys.argv[0], '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']

import OO_overlay as OO  # noqa: E402  (sets the tf22 argv/env before any W6T import)
import DK_league as dk  # noqa: E402
import W25_run as W  # noqa: E402

PY = W.PY
SV_W25, SV_DK2 = 'w25-qaopen-field-tf22-oosvg', 'w6t-league-02-tf22-stock-oosvg'
TEMP = Path('D:/Games/Paldea/temp')
RUNS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\runs')
ENV = {'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1', 'W6_TALK': 'tf22'}
ORDER = [role for role, _ in dk.ROLES]        # Katy .. Grusha, Rika, Poppy, Larry, Hassel, Geeta, Nemona


def wrap(plan, key, layer, sv):
    plan = dict(plan)
    ingredient = plan.pop(key)
    plan['w24_sv_ingredient'] = {'base_key': key, 'base_layer': layer, 'base': ingredient, 'sv': sv}
    return plan


def flags_for(i, role):
    own = dk.role_ids(role)['flag']
    prior_gyms = [dk.role_ids(r)['flag'] for r in ORDER[:min(i, 8)]]
    after = [own]
    if i < 8:
        after.append(f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{dk.GYMS[i][0].upper()}')
    if role == 'chairperson_01':
        after.append(dk.CHAMPION)
    before_set = list(prior_gyms)
    if i >= 8:                                    # E4 and later: all eight badges (via the eight wins) + earlier E4 wins
        before_set = [dk.role_ids(r)['flag'] for r in ORDER[:i]]
    return dict(before_set=before_set, before_clear=[own], after_set=after)


def label(i):
    return f'oo-s{i + 1:02}'


def write_w25_chain():
    m = json.loads((OO.DK_TF22 / 'manifest.json').read_text(encoding='utf-8-sig'))
    pos = {a['role']: a['position'] for a in m['actors']}
    out = []
    for i, role in enumerate(ORDER):
        name, _ = OO.ROLE_KEY[role]
        lab, seed = label(i), (label(i - 1) if i else None)
        x, y, z = pos[role]
        purpose = (f'OO: {name} ({role}) with the W24 REV 04 SV model and the tf22 SV trainer name on the W25 qa-open '
                   f'field stage -tf22 (stage {SV_W25}). Route = W25 Tulip c01 / Katy route: four facing taps at the '
                   f'actor, battle 3400, re-talk (no rematch), save; win flag{" + badge" if i < 8 else ""} must be set. '
                   + (f'Seeded from {seed}\'s save (badge/win gate).' if seed else 'First link of the chain; Lumiose seed.')
                   + ' Check: SV model + name "' + name.split(' (')[0] + '" in the intro, no stock Z-A trainer.')
        spath, plan = W.control(lab, 'qa-open', 'field', 'stock', [('leader',), ('battle', 3400), ('leader',), ('save',)],
                                0, [x + 1.0, y + 1.5, z], flags_for(i, role), purpose, seed=seed)
        plan = wrap(plan, 'w6t_ingredient', 'W25_run', SV_W25)
        plan['w24_sv_ingredient']['base']['qa_label'] = lab
        (HERE / f'W25_{lab}.json').write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
        spec = json.loads(spath.read_text(encoding='utf-8'))
        spec['command'] = [PY, '-B', (HERE / 'W25_run.py').as_posix(), '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b',
                           '--run', (HERE / f'W25_{lab}.json').as_posix()]
        spec['env'] = dict(ENV)
        spath.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
        out.append(spath)
    return out


def write_katy_dk():
    src = json.loads((TEMP / 'lf2/lf2-10.json').read_text(encoding='utf-8-sig'))
    spec = json.loads((TEMP / 'lf2/lf2-10-spec.json').read_text(encoding='utf-8-sig'))
    lab = 'oo-k01'
    src['label'] = lab
    src['w6t_ingredient']['qa_label'] = lab
    plan = wrap(src, 'w6t_ingredient', 'DK_run', SV_DK2)
    ppath = HERE / f'OO_{lab}.json'
    ppath.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    spec['label'] = f'paldea-unified-za-{lab}'
    spec['purpose'] = ('OO: lf2-10 (tf22 Katy battle, League release 02, qa-open) with Katy drawn by her own SV model (W24 '
                       f'REV 04, stage {SV_DK2}, template 4023) and her tf22 name key. Same input/captures/stop as lf2-10. '
                       'Check the intro name "Katy" and the SV model in the field and battle frames.')
    spec['command'] = spec['command'][:-1] + [ppath.as_posix()]
    spec['env'] = dict(spec.get('env', {}))
    spath = HERE / f'OO_{lab}-spec.json'
    spath.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return [spath]


def main():
    specs = write_katy_dk() + write_w25_chain()
    for r in specs:
        label_ = json.loads(r.read_text(encoding='utf-8'))['label']
        for d in (label_, label_.removeprefix('paldea-unified-za-'), label_.removeprefix('paldea-')):
            if (RUNS / d).exists():
                raise ValueError(f'label already used under private/runs: {d}')
    lines = []
    for r in specs:
        res = ''
        if _flags:
            p = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), '--deep', str(r)], capture_output=True, text=True)
            res = '  # lint: ' + (p.stdout.strip() or p.stderr.strip())[-160:].replace('\n', ' | ')
        lines.append(r.as_posix() + res)
    (TEMP / 'oo-new-specs.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
