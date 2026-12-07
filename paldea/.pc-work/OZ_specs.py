"""OZ: fresh-label battle specs for the SV-model battle NPCs (static; writes plans/specs, lists them in
D:/Games/Paldea/temp/oz-new-specs.txt). Routes are copied, not invented:

  oz-a01 Arven  (pepper_00, Poco Path lighthouse)  \\ W6T_trainers.control (the a23h / jl01 Fix 21 talk -> battle ->
  oz-a02 Penny  (botan_01, Mesagoza South stand-in) /  win -> talk-again route), anchor = the NPC, on the oz stage
  oz-a03 W6C Nemona (npc_pld_w6_nemona, now with tf22 name + W24 model) the same control at her W6C spot
  oz-a04 EK5 opening Nemona: lf-ek5-a (the tf22 EK5 route) wrapped with ek5-tf22-ozsv
  oz-a05 PG badge-battle Nemona (first site, Bug gym): lf2-062's ET-combined tf22 value + W25_run schedule (four facing
         taps, battle 3400, re-talk, save) wrapped with pg2-tf22-qaopen-ozsv; seeded from the lf2-061 save
         (CROSSOVER_PG_BADGES_2 set by the Katy badge leg; run lf2-06 leg 1 first)

oz-a01..a03 mount: W6T tf22 -> OZ delta (OZ_layer) -> W24 delta (W24_sv_layer). All keep stage label rules: names unused
under private/runs. The native battle for every one of these is unverified.

    python -B OZ_specs.py [--lint]
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_lint = '--lint' in sys.argv[1:]
sys.argv = [sys.argv[0], '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']

import OZ_overlay as OZO  # noqa: E402  (tf22 argv/env + W24 REV 04 pack set)
import OZ_stage as S  # noqa: E402
import PG_progression as pg  # noqa: E402
import W25_run as W  # noqa: E402

w = S.w
PY = W.PY
TEMP = Path('D:/Games/Paldea/temp')
RUNS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\runs')
ENV = {'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1', 'W6_TALK': 'tf22'}
CWD = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'
RUN = (HERE / 'OZ_run.py').as_posix()


def stage_manifest():
    return json.loads(Path(S._long(S.OUT / 'manifest.json')).read_text(encoding='utf-8'))


def write(label, plan, purpose, mode, timeout=2400):
    ppath = HERE / f'OZ_{label}.json'
    ppath.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    spec = dict(label=f'paldea-unified-za-{label}', purpose=purpose, cwd=CWD, timeout_seconds=timeout,
                command=[PY, '-B', RUN, '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b', '--mode', mode,
                         '--run', ppath.as_posix()], env=dict(ENV))
    spath = HERE / f'OZ_{label}-spec.json'
    spath.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return spath


def w6t_plan(label, anchor_xyz):
    plan = w.control(label, {'za_xyz': anchor_xyz})
    ingredient = plan.pop('w6t_ingredient')
    ingredient['qa_label'] = label
    plan['w24_sv_ingredient'] = {'base_key': 'oz_ingredient', 'base_layer': 'OZ_layer',
                                 'base': {'oz': S.STAGE_NAME, 'w6t': ingredient}, 'sv': 'oz-ap-tf22-ozsv'}
    return plan


def specs():
    m = stage_manifest()
    sites = {s['who']: s for s in m['sites']}
    out = []
    for label, who in (('oz-a01', 'Arven'), ('oz-a02', 'Penny')):
        s = sites[who]
        plan = w6t_plan(label, s['za_xyz'])
        out.append(write(label, plan, (
            f'OZ: {who} ({s["story"]}) as a tf22 battle NPC with her/his own W24 REV 04 SV model. Route = W6T control '
            f'(a23h / jl01 Fix 21 pattern): four facing taps at the NPC, pre-battle call, battle, win, talk again, camera '
            f'pan. Stage oz-ap-tf22 over the W6T tf22 stack, then oz-ap-tf22-ozsv. Check: the intro reads '
            f'"{who}" (trNameLabel {s["name_label"]}), the SV model stands at {s["za_xyz"]}, a battle starts. '
            f'Site is {"the lighthouse landing +4 east" if who == "Arven" else "a stand-in at the Mesagoza South landing"}.'),
            'w6t'))
    base = json.loads((S.B.OVERLAY / 'overlay-manifest.json').read_text(encoding='utf-8'))   # W6C's (Nemona is W6C)
    nem = base['npc_positions']['npc_pld_w6_nemona']
    plan = w6t_plan('oz-a03', nem)
    out.append(write('oz-a03', plan, (
        'OZ: the W6C Los Platos Nemona (npc_pld_w6_nemona) now with the tf22 name key TRNAME_NEMO and the W24 REV 04 '
        'Nemona model (tr0040_friend-tr0040_00). Same W6T control as oz-a01. Check: intro "Nemona", SV model, battle '
        'starts (her party follows the starter work, mizu fallback).'), 'w6t'))
    # EK5 opening: lf-ek5-a wrapped
    src = json.loads((TEMP / 'lf/specs/lf-ek5-a.json').read_text(encoding='utf-8-sig'))
    src['label'] = 'oz-a04'
    value = src.pop('w6c_ingredient')
    src['w24_sv_ingredient'] = {'base_key': 'w6c_ingredient', 'base_layer': 'EK5_run', 'base': value,
                                'sv': 'ek5-tf22-ozsv'}
    espec = json.loads((TEMP / 'lf/specs/lf-ek5-a-spec.json').read_text(encoding='utf-8-sig'))
    out.append(write('oz-a04', src, (
        'OZ: lf-ek5-a (the tf22 SV opening: house -> Clavell starter -> Nemona battle) with the opening Nemona drawn by '
        'her W24 REV 04 SV model (stage ek5-tf22-ozsv, key tr0040_friend-tr0040_00) and her tf22 name key kept. Same input, '
        'captures and stop as lf-ek5-a. ' + espec['purpose'][espec['purpose'].index('Readout'):]), 'ek5',
        espec.get('timeout_seconds', 2400)))
    # PG badge Nemona (site 0): ET-combined value of lf2-062, W25 schedule, seeded from lf2-061
    pm = json.loads(Path(S._long(OZO.PG_STAGE / 'manifest.json')).read_text(encoding='utf-8'))
    site = pm['sites'][0]
    x, y, z = site['za_xyz']
    steps = [('leader',), ('battle', 3400), ('leader',), ('save',)]
    ev, caps, end = W.schedule(steps, 0)
    if end + 100 > 15800:
        raise ValueError('PG schedule too long')
    tpl = json.loads((TEMP / 'lf2/lf2-062.json').read_text(encoding='utf-8-sig'))
    value = dict(tpl['w6t_ingredient'], qa_label='oz-a05', travel_position=[round(x + 1.0, 3), round(y + 1.5, 3), round(z, 3)])
    flags = dict(before_set=[pg.REACHED[2]], before_clear=[pg.DONE[4]], after_set=[pg.DONE[4]])
    capt = sorted({4220, 8900, *caps})
    while len(capt) > 18:
        capt.pop(len(capt) // 2)
    stop = min(15800, end + 300)
    plan = dict(label='oz-a05', stop_frame=stop, capture_frames=[c for c in capt if c < stop], input=W.BOOT + ',' + ','.join(
        f'{t}:{b}:{n}' for t, b, n in sorted(ev)), trace_reads=True,
        w24_sv_ingredient={'base_key': 'w6t_ingredient', 'base_layer': 'W25_run', 'base': value,
                           'sv': 'pg2-tf22-qaopen-ozsv'},
        w25_expect=flags, w25_steps=[list(s) for s in steps], qa_save_seed='lf2-061')
    out.append(write('oz-a05', plan, (
        f'OZ: PG badge-battle Nemona at the Bug gym ({site["npc"]}, rival 4) with her W24 REV 04 SV model and her tf22 name '
        'key. ET-combined tf22 stack (lf2-062 value) + W25_run route: four facing taps, battle 3400, re-talk, save. '
        'Seed = the lf2-061 save (Katy badge leg, CROSSOVER_PG_BADGES_2 set): run lf2-06 leg 1 first. Win or loss sets '
        f'{pg.DONE[4]}. Check the SV model and the intro name "Nemona".'), 'pg', 3600))
    return out


def main():
    paths = specs()
    for r in paths:
        label = json.loads(r.read_text(encoding='utf-8'))['label']
        for d in (label, label.removeprefix('paldea-unified-za-'), label.removeprefix('paldea-')):
            if (RUNS / d).exists():
                raise ValueError(f'label already used under private/runs: {d}')
    lines = []
    for r in paths:
        res = ''
        if _lint:
            p = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), '--deep', str(r)], capture_output=True, text=True)
            res = '  # lint: ' + (p.stdout.strip() or p.stderr.strip())[-160:].replace('\n', ' | ')
        lines.append(r.as_posix() + res)
    (TEMP / 'oz-new-specs.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
