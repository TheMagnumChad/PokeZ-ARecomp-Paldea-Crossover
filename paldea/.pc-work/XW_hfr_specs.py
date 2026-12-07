"""XW: stage-0 high-frame-rate specs on the frozen base vhn-g-fc7562ebc9, host za-mh-78 (XW_hfr_stage0.patch as mh-78).
Writes, like VH_nemona.variant(): the plan into snap-fc7562ebc9/<label>.json, a readable copy and <label>-spec.json
into D:/Games/Paldea/temp/vh. Refuses a label that exists anywhere. Does NOT queue anything.
  vhn-120w  stock Lumiose street walk, LARECOMP_HFR=120 (boot-check verdict: captures + no aborts)
  vhn-120c  the same walk at 60 on mh-78 (control: same tick-keyed plan)
  vhn-120t  the teaser battle (vhn-90h's plan) at LARECOMP_HFR=120
All three: LARECOMP_INPUT_KEY=ticks (plan numbers are game ticks), CLOCK_GET_LOG / LOG_PACE / FPS_INTERVAL=1 / LOG_HITCH_MS.
  XW_hfr_specs.py [--check]   (--check: build in memory and validate, write nothing)
"""
import json
import sys
from pathlib import Path

TEMP = Path('D:/Games/Paldea/temp/vh')
SNAP = TEMP / 'snap-fc7562ebc9'
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
BASE = 'vhn-90h'                   # the teaser on this base (lead 90h)
HOST = 'za-mh-78'
LOGS = {'LARECOMP_INPUT_KEY': 'ticks', 'LARECOMP_CLOCK_GET_LOG': '1', 'LARECOMP_LOG_PACE': '1',
        'LARECOMP_FPS_INTERVAL': '1', 'LARECOMP_LOG_HITCH_MS': '25'}
# Walk (ticks): Continue at 900 as the teaser; field by ~1850 (the teaser's PLUS); walk 300 ticks (5 s), three rolls,
# walk back 300. VQ's vhn-97h draft route, cut before the travel menu.
WALK_INPUT = '900:A:10,2520:STICK_UP:300,2900:B:6,2960:B:6,3020:B:6,3200:STICK_DOWN:300'
WALK_CAPS = [2400, 2520, 2670, 2820, 2915, 2975, 3035, 3200, 3350, 3500, 3650]
WALK_STOP = 3700


def used(label):
    return any(p.exists() for p in (PRIVATE / 'runs' / label, PRIVATE / 'unified-za-qa' / label, SNAP / f'{label}.json',
                                    TEMP / f'{label}.json', TEMP / f'{label}-spec.json'))


def build():
    plan0 = json.loads((SNAP / f'{BASE}.json').read_text(encoding='utf-8'))
    spec0 = json.loads((TEMP / f'{BASE}-spec.json').read_text(encoding='utf-8'))
    env0 = {k: v for k, v in spec0['env'].items() if k != 'LARECOMP_LOG_XFB_READS'}
    env0.update(LOGS, VP_TEST_HOST=HOST)
    walk = dict(plan0, input=WALK_INPUT, capture_frames=WALK_CAPS, stop_frame=WALK_STOP, function_profile_var=[],
                boot_check=True)
    rows = {
        'vhn-120w': (walk, dict(env0, LARECOMP_HFR='120', LARECOMP_QA_WALL_S='900'), 1200,
                     'XW HFR stage 0, arm B walk: stock Lumiose street at LARECOMP_HFR=120, tick-keyed. '),
        'vhn-120c': (walk, dict(env0, LARECOMP_QA_WALL_S='900'), 1200,
                     'XW HFR stage 0, control: the same walk at 60 on mh-78 (HFR off), tick-keyed. '),
        'vhn-120t': (plan0, dict(env0, LARECOMP_HFR='120', LARECOMP_QA_WALL_S='2400'), 3600,
                     'XW HFR stage 0, teaser battle (vhn-90h plan) at LARECOMP_HFR=120, tick-keyed. '),
    }
    judge = ('Not sped up = "[hfr] on: 120 fps" then "[hfr] ~120 fps, the world at ~100% of normal speed" lines; ticks per '
             'wall second ~60 (tick T at clock frame F: F/T ~2 at 120, ~1 at 60); captures at equal ticks match the 60 '
             'control (position, walk pose, clock); [clockget] summary per caller (reads a frame ~2x at 120 is expected: '
             'per tick equal). Verdict line of the runner is coarse (frames + no aborts); read the logs. Not queued.')
    out = {}
    for label, (plan, env, timeout, purpose) in rows.items():
        assert not used(label), f'label used: {label}'
        p = dict(plan, label=label, shared_build=True)
        caps, stop = p['capture_frames'], p['stop_frame']
        assert 30 <= stop <= 17200 and len(caps) <= 18 and caps == sorted(set(caps)) and all(0 < c < stop - 1 for c in caps)
        assert max(int(k.split(':')[0]) + int(k.split(':')[2]) for k in p['input'].split(',')) < stop
        pp = SNAP / f'{label}.json'
        spec = dict(spec0, label=label, command=[spec0['command'][0], '-B', (SNAP / 'run2.py').as_posix(), pp.as_posix()],
                    env=env, timeout_seconds=timeout, purpose=purpose + judge)
        out[label] = (p, spec)
    return out


def main(argv):
    rows = build()
    if argv == ['--check']:
        print('check ok:', ', '.join(rows))
        return 0
    for label, (plan, spec) in rows.items():
        text = json.dumps(plan, indent=1)
        (SNAP / f'{label}.json').write_text(text, encoding='utf-8')
        (TEMP / f'{label}.json').write_text(text, encoding='utf-8')
        (TEMP / f'{label}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
        print((TEMP / f'{label}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
