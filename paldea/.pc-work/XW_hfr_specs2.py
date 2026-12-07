"""XW: vhn-60t = vhn-120t's teaser plan at 60 on mh-78 (HFR off), same tick-keyed captures: the like-for-like control
for banners and hits. Same layout and refusal rules as XW_hfr_specs.py (imported). Not queued.
  XW_hfr_specs2.py [--check]
"""
import json
import sys

import XW_hfr_specs as S

LABEL = 'vhn-60t'


def build():
    plan = json.loads((S.SNAP / 'vhn-120t.json').read_text(encoding='utf-8'))
    spec = json.loads((S.TEMP / 'vhn-120t-spec.json').read_text(encoding='utf-8'))
    assert spec['env'].get('LARECOMP_HFR') == '120' and not S.used(LABEL), 'vhn-120t missing or vhn-60t used'
    env = {k: v for k, v in spec['env'].items() if k != 'LARECOMP_HFR'}
    plan = dict(plan, label=LABEL)
    pp = S.SNAP / f'{LABEL}.json'
    spec = dict(spec, label=LABEL, env=env, command=[*spec['command'][:-1], pp.as_posix()],
                purpose='XW HFR stage 0, control: the vhn-120t teaser plan at 60 on mh-78 (HFR off), tick-keyed; banners '
                        '(challenge / send-out / Victory) and hits compared with vhn-120t at equal ticks. '
                        + spec['purpose'].split('tick-keyed. ', 1)[1])
    return plan, spec


def main(argv):
    plan, spec = build()
    if argv == ['--check']:
        print('check ok:', LABEL)
        return 0
    text = json.dumps(plan, indent=1)
    (S.SNAP / f'{LABEL}.json').write_text(text, encoding='utf-8')
    (S.TEMP / f'{LABEL}.json').write_text(text, encoding='utf-8')
    (S.TEMP / f'{LABEL}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
    print((S.TEMP / f'{LABEL}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
