"""XW: vhn-122d = the vhn-122c walk at 120 + LARECOMP_KLOCK_FAST=1 + LARECOMP_PROF_SVC=1, default core mask: separates the
klock change from vhn-122a's cores (122b has both). Launch-refused (host_switches) until VQ's next base lists both
switches, like 122b. Layout and refusal rules as XW_cpu_specs2.py. Not queued.   XW_cpu_specs3.py [--check]
"""
import json
import sys

import XW_cpu_specs2 as C

S = C.S
LABEL = 'vhn-122d'


def build():
    plan = json.loads((C.SNAP / 'vhn-122c.json').read_text(encoding='utf-8'))
    spec = json.loads((S.TEMP / 'vhn-122c-spec.json').read_text(encoding='utf-8'))
    assert not S.used(LABEL) and not (C.SNAP / f'{LABEL}.json').exists(), f'label used: {LABEL}'
    assert not any(k in spec['env'] for k in (*C.CORES, *C.KLOCK)), 'vhn-122c is not the plain control'
    pp = C.SNAP / f'{LABEL}.json'
    return dict(plan, label=LABEL), dict(spec, label=LABEL, env={**spec['env'], **C.KLOCK},
                                         command=[*spec['command'][:-1], pp.as_posix()],
                                         purpose='XW CPU 120: control + fast kernel signals + svc profile, 4 cores (mh-80). ' + C.READ)


def main(argv):
    plan, spec = build()
    if argv == ['--check']:
        print('check ok:', LABEL)
        return 0
    text = json.dumps(plan, indent=1)
    (C.SNAP / f'{LABEL}.json').write_text(text, encoding='utf-8')
    (S.TEMP / f'{LABEL}.json').write_text(text, encoding='utf-8')
    (S.TEMP / f'{LABEL}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
    print((S.TEMP / f'{LABEL}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
