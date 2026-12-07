"""XW r35 lever (a): wait before play and opening-chain finish when the chain's early stages run in the boot set
(static: XW_firstplay_estimate.simulate over the merged plan, read-only).
Boot set = XW_boot_steps.json steps (+ the moved steps); a quarter of the threads while the recompile runs (5.5 min,
x1.4 on 8 threads); wait = max(boot wall, recompile). Durations: XW_boot_steps estimate_s (M/B/G), else plan est.
Finding behind the variants: w24-boot-mom's depend on w16-extract reads nothing of W16 (W24_convert3 and every module
it imports: 0 references to w16), and w16-extract is not in the boot set, so the runner already ignores it there;
the r34 Set 1 model made the chain wait on it at the per-set W21 time (4.9 / 7.5 min). drop_depends removes it.
  XW_boot_lever.py        prints the variants, writes D:/Games/Paldea/temp/xw/r35/boot-lever.json
"""
import json
from pathlib import Path

import XW_firstplay_estimate as E

PLAN = Path('D:/Games/Paldea/temp/xw/merged-plan.json')
BOOT = json.loads(Path(__file__).with_name('XW_boot_steps.json').read_text(encoding='utf-8'))
CHAIN = {'te-nr': 19, 'te-ok': 23, 'te-oy': 9, 'te-pk': 59}          # M (XW_opening_owned.py stage wall_s)
TE = 146                                                            # M, full te-te (XW_te_rowpatch: no row-patch shortcut)
VARIANTS = {'today': [], 'chain-to-pk': list(CHAIN), 'chain-to-pk+w16': [*CHAIN, 'w16-extract'],
            'chain-to-te': [*CHAIN, 'te-te'], 'chain-to-te+w16': [*CHAIN, 'te-te', 'w16-extract']}


def run(extra_steps):
    steps = json.loads(PLAN.read_text(encoding='utf-8'))['steps']
    steps['w24-boot-mom']['depends'] = [d for d in steps['w24-boot-mom']['depends'] if d != 'w16-extract']
    steps['te-te']['depends'] = ['te-pk']
    est = {k: tuple(v) for k, v in BOOT['estimate_s'].items() if k != 'note'}
    est.update({k: ('M', v) for k, v in CHAIN.items()}, **{'te-te': ('M', TE)})
    rows = [{'step': s} for s in [*BOOT['steps'], *extra_steps]]
    for s, o in BOOT['steps'].items():
        steps[s]['depends'] = [d for d in steps[s]['depends'] if d not in o.get('drop_depends', ())]
    out = {}
    for name, cpus, free, factor in (('16t', 16, 24, 1.0), ('8t', 8, 11, 1.4)):
        b = E.simulate(rows, steps, max(1, cpus // 4), free - 4, True, est)   # (steps unscaled, as --boot: the 5.6 / 7.7 figures)
        rec = 5.5 * factor
        out[name] = {'boot_wall_min': b['wall_min'], 'recompile_min': round(rec, 1),
                     'wait_min': round(max(b['wall_min'], rec), 1), 'critical_last': b['critical_last']}
    return out


def main():
    res = {k: run(v) for k, v in VARIANTS.items()}
    Path('D:/Games/Paldea/temp/xw/r35/boot-lever.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
