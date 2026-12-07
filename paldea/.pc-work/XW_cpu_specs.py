"""XW: CPU-budget measurement specs (XW_cpu120.md), runnable now on host za-mh-75 (no mh-78 switches):
  vhn-121p  the vhn-120c stock Lumiose walk at 60, LARECOMP_LOG_PACE=1 + LARECOMP_VK_PROF=1 (frame-keyed: mh-75 has no
            LARECOMP_INPUT_KEY; the numbers are the same, read as frames)
  vhn-121q  the vhn-90h teaser at 60, same switches (its LARECOMP_FNPROF window f14000-15400 stays: guest calls a frame)
Same layout and refusal rules as XW_hfr_specs.py (imported). Not queued.   XW_cpu_specs.py [--check]
"""
import json
import sys

import XW_hfr_specs as S

HOST = 'za-mh-75'
DROP = ('LARECOMP_HFR', 'LARECOMP_INPUT_KEY', 'LARECOMP_CLOCK_GET_LOG', 'LARECOMP_FPS_INTERVAL', 'LARECOMP_LOG_HITCH_MS')
ADD = {'LARECOMP_LOG_PACE': '1', 'LARECOMP_VK_PROF': '1', 'LARECOMP_LOG_HITCH_MS': '25'}
WHY = ('Reads: per frame "[pace] period/blocked/busy/cost (queue wait, cpu, render cpu, gpu wait, submit, present, hooks, '
       'lock)" = the presenting game thread\'s CPU ms and the render thread\'s CPU ms of each 16.7 ms; per window [vkprof] '
       'render-thread split. 120 needs both under ~8 ms. Not queued.')


def build():
    rows = {'vhn-121p': ('vhn-120c', 'XW CPU budget, stock Lumiose walk at 60 (mh-75). '),
            'vhn-121q': ('vhn-120t', 'XW CPU budget, the teaser at 60 (mh-75). ')}
    out = {}
    for label, (src, purpose) in rows.items():
        assert not S.used(label), f'label used: {label}'
        plan = dict(json.loads((S.SNAP / f'{src}.json').read_text(encoding='utf-8')), label=label)
        spec = json.loads((S.TEMP / f'{src}-spec.json').read_text(encoding='utf-8'))
        env = {k: v for k, v in spec['env'].items() if k not in DROP}
        env.update(ADD, VP_TEST_HOST=HOST)
        pp = S.SNAP / f'{label}.json'
        out[label] = (plan, dict(spec, label=label, env=env, command=[*spec['command'][:-1], pp.as_posix()],
                                 purpose=purpose + WHY))
    return out


def main(argv):
    rows = build()
    if argv == ['--check']:
        print('check ok:', ', '.join(rows))
        return 0
    for label, (plan, spec) in rows.items():
        text = json.dumps(plan, indent=1)
        (S.SNAP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
        print((S.TEMP / f'{label}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
