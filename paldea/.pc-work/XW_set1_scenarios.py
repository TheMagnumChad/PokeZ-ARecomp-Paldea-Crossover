"""XW: Set 1 ready time (minutes after game start) under three assumptions, on the merged plan (read-only).
Earliest finish of every Set 1 overlay step from install start, through ALL its upstream steps (any set), each at its own
est_seconds (none = 150 s guess); unlimited parallel lanes (a lower bound: CPU sharing ignored), x1.4 on the 8-thread PC
(as the recompile). Set 1 ready = max(that - wait before play, the sets model's world/W12 time) + 90 s publish. W21 steps other than the
boot set and PER_STEP are taken as ready at the sets model's Set 1 time (they are built per set there).
Whole-region XT/XU steps wrongly tied to Set 1 are left out in all three (the helpers were asked to split them).
  today    as merged (r33: XN first-hour cast steps, xn-chars 396 s M, w24-full-cast 1,841 s B, w12-pokemon 225 s B)
  direct   + XW_open_direct.patch: te-te after te-pk, te-rf..te-su not built
  split    + first-area W12 (the first-hour cast is in the plan since r33):
           w12 Set 1 species (56 x 4.3 s / 4 + 82 s, the sets model) for w12-pokemon/w12-port-01, xr-w12-post x 56/1025
"""
import json
from pathlib import Path

PLAN = Path('D:/Games/Paldea/temp/xw/merged-plan.json')
DEFER = {'xt-wild-paldea', 'xt-town-paldea', 'xt-audio-stage2', 'xt-music-bank', 'xu-room-index', 'xu-npc-paths-03',
         'xu-anim-col', 'xu-world-col-anim01'}
WAIT = {'16t': 5.6, '8t': 7.7}
SETS_MODEL = {'16t': 4.9, '8t': 7.5}       # XW_firstplay_estimate --sets, Set 1 (world / W12 lanes)
PER_STEP = {'w24-full-cast', 'w12-pokemon', 'w12-port-01'}   # whole-set W21 steps not split by set today


_B = json.loads(Path(__file__).with_name('XW_boot_steps.json').read_text(encoding='utf-8'))
BOOT = set(_B['steps'])
BOOT_S = {k: v[1] for k, v in _B['estimate_s'].items() if k != 'note'}   # measured/bounded boot costs


def ready(steps, factor, wait, sets_min):
    fin = {}

    def f(s, seen=()):
        if s in fin:
            return fin[s]
        st = steps.get(s, {})
        if st.get('origin') == 'W21' and s not in BOOT and s not in PER_STEP:   # per-set world/W12: the sets model
            fin[s] = (wait + sets_min) * 60
            return fin[s]
        d = [x for x in st.get('depends') or [] if x in steps and x != 'bh-handoff' and x not in seen]
        cost = float(BOOT_S.get(s) or st.get('est_seconds') or 150) * factor
        fin[s] = max([f(x, seen + (s,)) for x in d], default=0.0) + cost
        return fin[s]
    ids = [s for s, v in steps.items() if v.get('lands_in') == 'Set 1' and v.get('origin') != 'W21' and s not in DEFER
           and not (v.get('enabled') is False or v.get('reference_only'))]
    crit = max(ids, key=f)
    return f(crit) / 60 - wait, crit


def main():
    base = json.loads(PLAN.read_text(encoding='utf-8'))['steps']
    out = {}
    XU_WHOLE = {'xu-npc-paths-02b', 'xu-col-index', 'xu-npc-paths-01c'}   # wait on xa-nav-rest-* / whole-region w4 ground
    for scen in ('today', 'direct', 'split', 'split-xu'):
        steps = json.loads(json.dumps(base))
        if scen != 'today':
            steps['te-te']['depends'] = ['te-pk']
            for s in ('te-rf', 'te-rn', 'te-ru', 'te-si', 'te-su'):
                steps.pop(s, None)
        if scen.startswith('split'):
            w12 = 56 * 4.3 / 4 + 82
            steps['w12-pokemon']['est_seconds'] = w12
            steps['w12-port-01']['est_seconds'] = w12
            steps['xr-w12-post']['est_seconds'] = round(1200 * 56 / 1025)
        for pc, factor in (('16t', 1.0), ('8t', 1.4)):
            DEFER.update(XU_WHOLE) if scen == 'split-xu' else None
            t, crit = ready(steps, factor, WAIT[pc], SETS_MODEL[pc])
            out.setdefault(scen, {})[pc] = (round(max(t, SETS_MODEL[pc]) + 1.5, 1), crit)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
