"""XW: proof runs for the giant -O1 game library (XW_build_giant_o1.py -> private/unified-za-host-02g), on the same frozen
base and host as their 'before' twins so the only difference is the library:
  vhn-122p  = vhn-121p (stock Lumiose walk at 60, LOG_PACE + VK_PROF, za-mh-75) + LARECOMP_QA_GAMELIB=giant-o1
  vhn-122q  = vhn-121q (the teaser at 60, same logs, its fnprof window)          + LARECOMP_QA_GAMELIB=giant-o1
  vhn-122r  = vhn-90h  (the plain teaser, no extra logs: correctness)            + LARECOMP_QA_GAMELIB=giant-o1
They launch only after (1) the build (XW_giant-o1-build-spec.json), (2) XW_mhrun_gamelib_apply.py --apply and
(3) a VH base whose allowlist has LARECOMP_QA_GAMELIB (and whose code/ copy of mh_module_run has the selector); VQ
re-keys them onto that base (then re-key 121p / 121q too, so before and after share it). Layout as XW_hfr_specs.py.
Not queued.   XW_giant_specs.py [--check]
"""
import json
import sys

import XW_hfr_specs as S

ROWS = {'vhn-122p': 'vhn-121p', 'vhn-122q': 'vhn-121q', 'vhn-122r': 'vhn-90h'}
WHY = {'vhn-122p': 'Compare with vhn-121p: XW_pace_read.py p50 / p95 "cpu" (presenting thread) and "render cpu"; same '
                   'walk captures. Lower cpu = the -O0 giants cost that much. ',
       'vhn-122q': 'Compare with vhn-121q: XW_pace_read.py in the battle; fnprof counts must match (same game work). ',
       'vhn-122r': 'Correctness vs vhn-90h: same battle lines (vh-battle-lines.txt: challenge, send-outs, moves, '
                   'result), WON written once, no [hang] / abort / crash, captures alike. A divergence, a hang or another '
                   'battle result = -O1 exposed undefined behaviour in a lifted giant: keep the stock library. '}


def build():
    out = {}
    for label, src in ROWS.items():
        assert not S.used(label), f'label used: {label}'
        plan = dict(json.loads((S.SNAP / f'{src}.json').read_text(encoding='utf-8')), label=label)
        spec = json.loads((S.TEMP / f'{src}-spec.json').read_text(encoding='utf-8'))
        pp = S.SNAP / f'{label}.json'
        out[label] = (plan, dict(spec, label=label, env={**spec['env'], 'LARECOMP_QA_GAMELIB': 'giant-o1'},
                                 command=[*spec['command'][:-1], pp.as_posix()],
                                 purpose=f'XW giant -O1 library, twin of {src}. ' + WHY[label] + 'Not queued.'))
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
