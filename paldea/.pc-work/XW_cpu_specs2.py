"""XW: stage-0 CPU specs for host za-mh-80 (cores + klock + presentation) on the frozen base vhn-g-fe3930da70.
Plan = vhn-85f3's (this base's ingredient block) with the vhn-120w stock Lumiose walk (input, captures, stop, boot check);
env = vhn-85f3's minus its GPU-timer / profile extras, plus the 120 walk switches and logs:
  vhn-122a  HFR=120 + LARECOMP_CORE_MASK=0xFF + LARECOMP_LOG_THREADS=1
  vhn-122b  vhn-122a + LARECOMP_KLOCK_FAST=1 + LARECOMP_PROF_SVC=1   (preflight FAILS until VQ's next base lists both)
  vhn-122c  control: HFR=120, neither
Layout and refusal rules as XW_hfr_specs.py. Not queued.   XW_cpu_specs2.py [--check]
"""
import json
import sys

import XW_hfr_specs as S

SNAP = S.TEMP / 'snap-fe3930da70'
BASE = 'vhn-85f3'
HOST = 'za-mh-80'
WALK = 'vhn-120w'
DROP = ('LARECOMP_LOG_XFB_READS', 'VH_PROFILE', 'LARECOMP_VK_GPU_TIMER')
COMMON = {'LARECOMP_HFR': '120', 'LARECOMP_INPUT_KEY': 'ticks', 'LARECOMP_LOG_PACE': '1', 'LARECOMP_FPS_INTERVAL': '1',
          'LARECOMP_LOG_HITCH_MS': '25', 'LARECOMP_QA_WALL_S': '900'}
CORES = {'LARECOMP_CORE_MASK': '0xFF', 'LARECOMP_LOG_THREADS': '1'}
KLOCK = {'LARECOMP_KLOCK_FAST': '1', 'LARECOMP_PROF_SVC': '1'}
READ = ('Read: XW_pace_read.py (presenting / render thread cpu per frame), "[hfr]" world speed and fps, "[kernel] core mask" '
        'and "[kernel] thread <h> core <c>" lines (thread count, cores asked), "[kernel] fast signals" and "[svcprof]" '
        '(calls / ms per thread and svc every 2 s). Compare with vhn-122c. Not queued.')


def build():
    plan0 = json.loads((SNAP / f'{BASE}.json').read_text(encoding='utf-8'))
    walk = json.loads((S.SNAP / f'{WALK}.json').read_text(encoding='utf-8'))
    spec0 = json.loads((S.TEMP / f'{BASE}-spec.json').read_text(encoding='utf-8'))
    env0 = {k: v for k, v in spec0['env'].items() if k not in DROP}
    env0.update(COMMON, VP_TEST_HOST=HOST)
    plan = dict(plan0, input=walk['input'], capture_frames=walk['capture_frames'], stop_frame=walk['stop_frame'],
                function_profile_var=[], boot_check=True)
    rows = {'vhn-122a': ({**env0, **CORES}, 'XW CPU 120: stock walk at 120, told 8 cores (mh-80). '),
            'vhn-122b': ({**env0, **CORES, **KLOCK}, 'XW CPU 120: vhn-122a + fast kernel signals + svc profile (mh-80). '),
            'vhn-122c': (env0, 'XW CPU 120: control, stock walk at 120, 4 cores, stock signals (mh-80). ')}
    out = {}
    for label, (env, purpose) in rows.items():
        assert not S.used(label) and not (SNAP / f'{label}.json').exists(), f'label used: {label}'
        pp = SNAP / f'{label}.json'
        out[label] = (dict(plan, label=label), dict(spec0, label=label, env=env, timeout_seconds=1200,
                                                    command=[spec0['command'][0], '-B', (SNAP / 'run2.py').as_posix(), pp.as_posix()],
                                                    purpose=purpose + READ))
    return out


def main(argv):
    rows = build()
    if argv == ['--check']:
        print('check ok:', ', '.join(rows))
        return 0
    for label, (plan, spec) in rows.items():
        text = json.dumps(plan, indent=1)
        (SNAP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
        print((S.TEMP / f'{label}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
