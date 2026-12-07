"""XW: per-function TIME on the game thread (the host's sampling profiler, platform/windows.c 668: every thread's
instruction pointer ~1 kHz -> data/build/samples.txt "<thread id> <rip> <count>"; map rips with tools/za/samples.py and
nm on the library), stock library vs the giant -O1 library, light and heavy scene:
  vhn-125w  vhn-121p walk,   stock library,  LARECOMP_SAMPLE=110,90   (the Lumiose walk: ~115-200 s after start)
  vhn-125x  vhn-121p walk,   giant-o1,       same window
  vhn-125t  vhn-121q teaser, stock library,  LARECOMP_SAMPLE=320,70   (the battle: ~320-400 s; runs vary +-40 s)
  vhn-125u  vhn-121q teaser, giant-o1,       same window
The game thread = the thread with the most samples inside lasgame.dll. Windows are wall seconds from start (the
sampler's only clock), set from vhn-84b / vhn-90g's "[vk] t=" lines. Launch after VQ's base allows LARECOMP_SAMPLE
(and LARECOMP_QA_GAMELIB) and re-keys them; not queued.   XW_sample_specs.py [--check]
"""
import json
from pathlib import Path
import sys

import XW_hfr_specs as S

ROWS = {'vhn-125w': ('vhn-121p', '110,90', None), 'vhn-125x': ('vhn-121p', '110,90', 'giant-o1'),
        'vhn-125t': ('vhn-121q', '320,70', None), 'vhn-125u': ('vhn-121q', '320,70', 'giant-o1')}


def build():
    out = {}
    for label, (src, window, lib) in ROWS.items():
        assert not S.used(label), f'label used: {label}'
        spec = json.loads((S.TEMP / f'{src}-spec.json').read_text(encoding='utf-8'))
        snap = Path(spec['command'][-1]).parent  # (the base the source spec runs on now: VQ re-keys)
        assert not (snap / f'{label}.json').exists(), f'label used: {label}'
        plan = dict(json.loads((snap / f'{src}.json').read_text(encoding='utf-8')), label=label)
        env = {k: v for k, v in spec['env'].items() if k != 'LARECOMP_VK_PROF'}  # (one profiler at a time)
        env.update(LARECOMP_SAMPLE=window, **({'LARECOMP_QA_GAMELIB': lib} if lib else {}))
        pp = snap / f'{label}.json'
        out[label] = (plan, dict(spec, label=label, env=env, command=[*spec['command'][:-1], pp.as_posix()],
                                 purpose=f'XW sampler on {src} ({lib or "stock library"}), window {window} s: per-function '
                                         'time on the game thread; data/build/samples.txt. Not queued.'))
    return out


def main(argv):
    rows = build()
    if argv == ['--check']:
        print('check ok:', ', '.join(rows))
        return 0
    for label, (plan, spec) in rows.items():
        text = json.dumps(plan, indent=1)
        (Path(spec['command'][-1])).write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}.json').write_text(text, encoding='utf-8')
        (S.TEMP / f'{label}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
        print((S.TEMP / f'{label}-spec.json').as_posix())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
