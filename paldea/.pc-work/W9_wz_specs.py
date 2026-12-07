"""W9 (Claude-3): write the Wild Zone 1 boss-fight plans/specs with the fixed lock-on input (W9_fight_input).

Run order (also in W9-HANDOFF.md):
  1. w9-wz-fight-02      paldea-wildzone-boss-reach       TR-W9-WZF2 (fight to the half-HP shield)
  2. w9-wz-typename-01   paldea-wildzone-tera-type-name   TR-W9-WZY2 (type override with the enum name
                                                           Hagane; lead adds the name to za_w9_layer ALLOWED)
  3. w9-wz-titan-02      paldea-wildzone-titan            TR-W9-WZG2
  (w9-wz-type-02 with the old numeric spelling is written too, only as a fallback comparison.)
Prefix up to f5800 is TR-W9-WZ's (Fletchling catch, repop wait, walk in, camera left), which put the
converted boss in front of the player in WZ, WZF and WZY. Static only: writes JSON, launches nothing.
"""
import json
from pathlib import Path

from W9_fight_input import catch_block, fight_block, press

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
SEED = 'stock-wild-target-01'
PREFIX = ['900:A:10', '2200:STICK_UP:100', '2500:A:10', '2840:STICK_UP:38', '3160:RSTICK_LEFT:15',
          '3340:ZL:650', '3478:ZR:24', '5600:STICK_UP:120', '5800:RSTICK_LEFT:60']
FIGHT_START, CYCLES = 5950, 9

RUNS = [
    ('w9-wz-fight-02', 'paldea-wildzone-boss-reach',
     'TR-W9-WZF2: converted Garchomp (x2 HP) fought with short ZL lock-on cycles, spaced moves and dodge rolls, '
     'to the half-HP Tera shield, then a catch try'),
    ('w9-wz-typename-01', 'paldea-wildzone-tera-type-name',
     'TR-W9-WZY2: Tera type override spelled with the type enum name (PokeType1=Hagane); lock-on panel '
     'should show Steel'),
    ('w9-wz-titan-02', 'paldea-wildzone-titan',
     'TR-W9-WZG2: giant Titan Dondozo (alpha, HP x4, no shield) fought with the fixed lock-on input'),
    ('w9-wz-type-02', 'paldea-wildzone-tera-type',
     'TR-W9-WZY fallback: numeric type spelling with the fixed input (only if WZY2 is unclear)'),
]


def control(label, overlay):
    inputs, captures = list(PREFIX), [5300, 5800]
    more, caps, t = fight_block(FIGHT_START, CYCLES)
    inputs += more
    captures += caps
    more, caps, t = catch_block(t + 30)
    inputs += more
    captures += caps
    stop = t + 200
    captures.append(stop - 50)
    return {'label': label, 'stop_frame': stop, 'capture_frames': sorted(set(captures)),
            'input': ','.join(inputs), 'trace_reads': True, 'w9_boss_ingredient': overlay,
            'qa_save_seed': SEED, 'render_at_1x': True}


def write(label, overlay, purpose):
    body = control(label, overlay)
    stem = label.replace('w9-', 'unified-za-w9-', 1)
    plan = HERE / f'{stem}.json'
    plan.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8')
    spec = {'label': f'paldea-{stem}', 'purpose': purpose, 'cwd': HERE.as_posix(),
            'timeout_seconds': int(body['stop_frame'] * 0.066) + 60,
            'command': [PY, '-B', f'{HERE.as_posix()}/run_lead_qa.py', plan.as_posix()]}
    (HERE / f'{stem[:-3]}-spec{stem[-3:]}.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return plan.name, body['stop_frame'], len(body['capture_frames'])


if __name__ == '__main__':
    for row in RUNS:
        print(*write(*row))
