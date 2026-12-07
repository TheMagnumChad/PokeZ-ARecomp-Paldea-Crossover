"""W9 (Claude-3, 2026-11-30): run plans + specs for the Paldea boss set (W9_paldea_set.py overlays).
Static: writes JSON next to this script, launches nothing. Runner limits asserted (<= 18 captures, stop <= 17200).

Which set runs depends on the -07 results (W9-HANDOFF.md, 2026-11-30 Paldea set entry):
  variant P   T1y reaches the arena (plain intro works)          -> t1tc-08, t1rt-08
  variant Pn  T1y reaches the arena but Zygarde's start message
              shows / the intro stalls at the message             -> t1tcn-08, t1rtn-08
  variant M   T1y white, T1m passes (arena needs a Mega boss)    -> wz-titanp2-qa-01, wz-terab-qa-01 (field route)
The field-route runs (M) need no intro at all, so they are also valid under P (Titans and Starmobiles are
fought in the open world in SV; seamless Paldea uses that route for them).
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_absol_specs as A  # noqa: E402
import W9_wz_specs as WZ  # noqa: E402

HERE = Path(__file__).resolve().parent

STORY = [  # (label, overlay, variant, purpose)
    ('w9-absol-t1tc-08', 'paldea-titan-chain-qa', 'P',
     'W9 Paldea set, variant P: Titan Dondozo phase 1 (giant) -> phase 2 (giant, Violet 4th move Order Up, stats x1.2) -> '
     'Tatsugiri, chained by s14 on battle type boss_pld_titan (plain intro), QA aid'),
    ('w9-absol-t1rt-08', 'paldea-raid-tera-qa', 'P',
     'W9 Paldea set, variant P: 6-star Garchomp raid as Rogue Tera (Steel) on boss_pld_tera_08 (plain intro cloned '
     'with Violet Steel Tera burst), own pattern, Tera shield at 50 %, aura + sparkle + type tag, QA aid'),
    ('w9-absol-t1tcn-08', 'paldea-titan-chain-nm-qa', 'Pn',
     'W9 Paldea set, variant Pn: t1tc-08 on boss_pld_plain_nomsg (Zygarde start message command renamed)'),
    ('w9-absol-t1rtn-08', 'paldea-raid-tera-nm-qa', 'Pn',
     'W9 Paldea set, variant Pn: t1rt-08 on boss_pld_tera_nomsg_08'),
    ('w9-absol-t2p-08', 'paldea-bosses-plain', 'any',
     'W9 Paldea set regression (T2): the full production set appended (413 files: 112 boss rows, 42 battle types, '
     'Tera intros/particles, own pattern) while the STOCK Mega Absol fight plays; expect stock intro + arena'),
]
FIELD = [
    ('w9-wz-titanp2-qa-01', 'paldea-wildzone-titan-p2-qa', 'M',
     'W9 Paldea set, field route: Titan Dondozo phase 2 (giant, Order Up, stats x1.2) in Wild Zone 1, QA aid'),
    ('w9-wz-terab-qa-01', 'paldea-wildzone-tera-boss-qa', 'M',
     'W9 Paldea set, field route: Rogue Tera Garchomp (Dragon aura, sparkle, shield) in Wild Zone 1, QA aid'),
]

CR_ARENA = [
    ('t1y', '07', 'paldea-boss-swap-zintro-cr02-qa', 'Check Garchomp arena entry and the plain intro with its Rogue cfg'),
    ('t1tc', '08', 'w9-titan-chain-cr02-qa', 'Check both Dondozo phases and the Tatsugiri finisher in the story arena'),
    ('t1rt', '08', 'w9-raid-tera-cr02-qa', 'Check the Steel Tera intro, Garchomp battle and shield trigger'),
    ('t2p', '08', 'paldea-bosses-plain-cr02', 'Replay the stock Mega Absol fight with the updated stock-profile roster mounted'),
    ('t1tcn', '08', 'w9-titan-chain-nm-cr02-qa', 'Use if the Titan intro names Zygarde or stalls at its start message'),
    ('t1rtn', '08', 'w9-raid-tera-nm-cr02-qa', 'Use if the Tera intro names Zygarde or stalls at its start message'),
]


def write_cr_arena():
    outputs = {}
    for variant, revision, overlay, purpose in CR_ARENA:
        stem = f'unified-za-w9-absol-{variant}'
        control = json.loads((HERE / f'{stem}-{revision}.json').read_bytes())
        control.update(label=f'w9-absol-{variant}-10', w9_boss_ingredient=overlay)
        name, spec = A.spec(control, purpose)
        if not (30 <= control['stop_frame'] <= 17200 and len(control['capture_frames']) <= 18
                and spec['timeout_seconds'] <= 3600):
            raise ValueError(f'CR runner bounds exceeded for {name}')
        outputs[HERE / (name + '.json')] = control
        outputs[HERE / f'{stem}-spec-10.json'] = spec
    for path in outputs:
        if path.exists():
            raise FileExistsError(f'CR run label already has a plan or spec: {path}')
    for path, body in outputs.items():
        with path.open('x', encoding='utf-8') as dest:
            dest.write(json.dumps(body, indent=2) + '\n')
        if '-spec-' in path.name:
            print(path.name)


def thin(frames, keep=18):
    frames = sorted(set(frames))
    if len(frames) <= keep:
        return frames
    step = (len(frames) - 1) / (keep - 1)
    return sorted({frames[round(i * step)] for i in range(keep)})


def field_write(label, overlay, purpose):
    body = WZ.control(label, overlay)
    body['capture_frames'] = thin([f for f in body['capture_frames'] if f < body['stop_frame'] - 1])
    assert len(body['capture_frames']) <= 18 and 30 <= body['stop_frame'] <= 17200, label
    stem = label.replace('w9-', 'unified-za-w9-', 1)
    plan = HERE / f'{stem}.json'
    plan.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8')
    spec = {'label': f'paldea-{stem}', 'purpose': purpose, 'cwd': HERE.as_posix(),
            'timeout_seconds': int(body['stop_frame'] * 0.066) + 60,
            'command': [WZ.PY, '-B', f'{HERE.as_posix()}/run_lead_qa.py', plan.as_posix()]}
    name = f'{stem[:-3]}-spec{stem[-3:]}.json'
    (HERE / name).write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return f'{name}  stop {body["stop_frame"]}  captures {len(body["capture_frames"])}'


def main():
    out = []
    for label, overlay, variant, purpose in STORY:
        out.append(f'[{variant}] ' + A.write(A.roof_fight7(label, overlay), purpose))
    for label, overlay, variant, purpose in FIELD:
        out.append(f'[{variant}] ' + field_write(label, overlay, purpose))
    print('\n'.join(out))


if __name__ == '__main__':
    if '--cr' in sys.argv:
        write_cr_arena()
    else:
        main()
