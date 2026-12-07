"""PM: native specs for the PG badge-battle Nemonas at all eight gym exteriors, with the seed each one needs.

Why a new seed leg. Nemona's first PG battle (rival 4) needs CROSSOVER_PG_BADGES_2 set and CROSSOVER_PG_NEMONA_04_DONE
clear (PG_progression.nemona_spawn / nemona_talk). A leader win sets BADGES_2 only when the player already holds exactly one
other badge (PG_progression leader rows: held 1 -> BADGES_2). The Katy leg alone (lf2-061 / lf2-25 / pg-badge-a01) leaves it
clear ("no badge-2 milestone" in PG's own spec), so OZ's oz-a05 seed (lf2-061) fails W25_run's before_set check. Chain:

    lf2-061  (ET-combined QA-open Katy win; fresh Lumiose seed; run lf2-06 first)   -> Bug badge, REACHED_2 clear
    pm-b02   (this file; seed lf2-061; second leader win = Brassius at the Kusa gym)  -> two badges, REACHED_2 set
    pm-n00 .. pm-n07 (this file; seed pm-b02; Nemona at the mushi, kusa, denki, mizu, normal, ghost, esper, koori gym)

Route for every Nemona leg is OZ's oz-a05 pattern (W25_run: four facing taps one unit +x of her, battle 3400, re-talk, save),
on the tf22 ET-combined stack (lf2-062's value) wrapped with the W24 REV 04 stage pg2-tf22-qaopen-ozsv. pm-n00 replaces
oz-a05 (same site, corrected seed). Nothing here has run natively.

    python -B PM_specs.py [--lint]       writes PM_pm-*.json + specs, lists them in D:/Games/Paldea/temp/pm-new-specs.txt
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
import OZ_specs as OZS  # noqa: E402
import PG_progression as pg  # noqa: E402
import W25_run as W  # noqa: E402

dk, w = pg.dk, pg.w
TEMP = OZS.TEMP
RUNS = OZS.RUNS
QA = Path(r'D:\Games\Paldea\pc-agent-20261114\private\unified-za-qa')
SEED_BADGE1 = 'lf2-061'
SEED_BADGE2 = 'pm-b02'
SECOND_KIND = 'kusa'                 # Brassius, Artazon: the next-easiest leader after Katy


def write(label, plan, purpose, timeout=3600):
    ppath = HERE / f'PM_{label}.json'
    ppath.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    spec = dict(label=f'paldea-unified-za-{label}', purpose=purpose, cwd=OZS.CWD, timeout_seconds=timeout,
                command=[W.PY, '-B', OZS.RUN, '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b', '--mode', 'pg',
                         '--run', ppath.as_posix()], env=dict(OZS.ENV))
    spath = HERE / f'PM_{label}-spec.json'
    spath.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return spath


def base_value(label, travel, tpl):
    """lf2-062's ET-combined tf22 value (stage hashes included) re-labelled and moved."""
    pg_manifest = OZO.PG_STAGE / 'manifest.json'
    if tpl['pg_sha256'] != w.sha(Path(OZS.S._long(pg_manifest)).read_bytes()):
        raise ValueError('lf2-062 value was built on a different PG stage than pg2/stock-qa-open')
    x, y, z = travel
    return dict(tpl, qa_label=label, travel_position=[round(x + 1.0, 3), round(y + 1.5, 3), round(z, 3)])


def schedule(steps):
    ev, caps, end = W.schedule(steps, 0)
    if end + 100 > 15800:
        raise ValueError('schedule too long')
    capt = sorted({4220, 8900, *caps})
    while len(capt) > 18:
        capt.pop(len(capt) // 2)
    stop = min(15800, end + 300)
    return dict(stop_frame=stop, capture_frames=[c for c in capt if c < stop],
                input=W.BOOT + ',' + ','.join(f'{t}:{b}:{n}' for t, b, n in sorted(ev)))


def leader_leg(tpl):
    """pm-b02: second leader win from the Katy save, plain ET-combined stack (no W24 wrapper), W25_run route."""
    m = json.loads((dk.STAGES / 'stock' / 'manifest.json').read_bytes())
    i = pg.KINDS.index(SECOND_KIND)
    actor = m['actors'][i]
    if actor['role'] != f'gym_{SECOND_KIND}_leader_01':
        raise ValueError('DK actor order changed')
    steps = [('leader',), ('battle', 3400), ('leader',), ('save',)]
    won1, won2 = (dk.role_ids(m['actors'][pg.KINDS.index(k)]['role'])['flag'] for k in ('mushi', SECOND_KIND))
    expect = dict(before_set=[won1, pg.badge('mushi')],
                  before_clear=[won2, pg.badge(SECOND_KIND), pg.REACHED[2], pg.DONE[4]],
                  after_set=[won2, pg.badge(SECOND_KIND), pg.REACHED[2]])
    plan = dict(label=SEED_BADGE2, trace_reads=True, **schedule(steps),
                w6t_ingredient=base_value(SEED_BADGE2, actor['position'], tpl),
                w25_expect=expect, w25_steps=[list(s) for s in steps], qa_save_seed=SEED_BADGE1)
    return write(SEED_BADGE2, plan, (
        f'PM seed leg: the second PG badge. From the lf2-061 save (Katy won, Bug badge held, REACHED_2 clear) win '
        f'{SECOND_KIND} leader (QA-open ET-combined tf22 stack): four facing taps one unit +x of the leader, battle 3400, '
        f're-talk, save. Save must gain the leader win, the {SECOND_KIND} badge and CROSSOVER_PG_BADGES_2 (the pm-n0x '
        f'Nemona legs seed from it). If the leader wins the flags stay clear and W25-outcome.json reports ok=false: '
        f'rerun with a stronger party. Run lf2-06 (leg 1 = lf2-061) first.'))


def nemona_leg(i, site, tpl):
    label = f'pm-n{i:02d}'
    steps = [('leader',), ('battle', 3400), ('leader',), ('save',)]
    x, y, z = site['za_xyz']
    expect = dict(before_set=[pg.REACHED[2]], before_clear=[pg.DONE[4]], after_set=[pg.DONE[4]])
    plan = dict(label=label, trace_reads=True, **schedule(steps),
                w24_sv_ingredient={'base_key': 'w6t_ingredient', 'base_layer': 'W25_run',
                                   'base': base_value(label, (x, y, z), tpl), 'sv': 'pg2-tf22-qaopen-ozsv'},
                w25_expect=expect, w25_steps=[list(s) for s in steps], qa_save_seed=SEED_BADGE2)
    kind = pg.KINDS[i]
    return write(label, plan, (
        f'PM: PG badge-battle Nemona at the {kind} gym ({site["npc"]}, rival 4) with her W24 REV 04 SV model and tf22 name '
        f'key: ET-combined tf22 stack + W25_run route (four facing taps one unit +x of her, battle 3400, re-talk, save), '
        f'stage pg2-tf22-qaopen-ozsv. SEED = the pm-b02 save (two badges, CROSSOVER_PG_BADGES_2 set, NEMONA_04_DONE clear); '
        f'run lf2-06 then pm-b02 first. She appears only while that flag state holds, so seeing her at all is the first '
        f'check (placement NPC after a Continue load); win or loss sets {pg.DONE[4]}. Check the SV model and the intro '
        f'name "Nemona".'))


def specs():
    pm = json.loads(Path(OZS.S._long(OZO.PG_STAGE / 'manifest.json')).read_text(encoding='utf-8'))
    tpl = json.loads((TEMP / 'lf2/lf2-062.json').read_text(encoding='utf-8-sig'))['w6t_ingredient']
    out = [leader_leg(tpl)]
    out += [nemona_leg(i, s, tpl) for i, s in enumerate(pm['sites'])]
    return out


def main():
    paths = specs()
    for r in paths:
        label = json.loads(r.read_text(encoding='utf-8'))['label']
        for d in (label, label.removeprefix('paldea-unified-za-'), label.removeprefix('paldea-')):
            if (RUNS / d).exists() or (QA / d).exists():
                raise ValueError(f'label already used: {d}')
    lines = []
    for r in paths:
        res = ''
        if _lint:
            p = subprocess.run([W.PY, '-B', str(HERE / 'BF_spec_lint.py'), '--deep', str(r)], capture_output=True, text=True)
            res = '  # lint: ' + (p.stdout.strip() or p.stderr.strip())[-200:].replace('\n', ' | ')
        lines.append(r.as_posix() + res)
    (TEMP / 'pm-new-specs.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(l[:260] for l in lines))


if __name__ == '__main__':
    main()
