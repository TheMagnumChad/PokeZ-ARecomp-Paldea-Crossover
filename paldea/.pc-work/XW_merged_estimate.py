"""XW: the first-play estimator on the merged plan (D:/Games/Paldea/temp/xw/merged-plan.json, XW_overlay_merge.py).
Overlay steps join the set they land in as one more lane of set_seconds (list-scheduled on cpus//2 workers by their
own est_seconds; none given = 150 s G, as simulate); boot overlay steps and the boot set's upstream steps outside it
(the gap: today w19-items -> w18-custom/w20-moves -> w12-pokemon -> w12-port-01) are reported separately and
left out of the lanes. XW_EST_DEFER=id,id moves steps to 'rest' (what-if). Kinds: M measured, B bounded, G/none guessed (share by seconds).
  XW_merged_estimate.py   (read-only; prints JSON)
"""
import heapq
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PLAN = Path('D:/Games/Paldea/temp/xw/merged-plan.json')


def cost(s):
    return float(s.get('est_seconds') or 150), (s.get('est_kind') or 'G') if s.get('est_seconds') else 'G'


def lane(ids, steps, workers):
    """Wall seconds of ids on workers, depends inside ids respected (topological list scheduling)."""
    done, t, free, left = {}, 0.0, [0.0] * workers, set(ids)
    while left:
        ready = sorted(i for i in left if all(d in done or d not in ids for d in steps[i].get('depends') or ()))
        if not ready:
            break
        for i in ready:
            w = heapq.heappop(free)
            start = max([w] + [done[d] for d in steps[i].get('depends') or () if d in done])
            done[i] = start + cost(steps[i])[0]
            heapq.heappush(free, done[i])
            left.discard(i)
    return max(done.values(), default=0.0)


def share(ids, steps):
    tot = {'M': 0.0, 'B': 0.0, 'G': 0.0}
    for i in ids:
        c, k = cost(steps[i])
        tot[k if k in tot else 'G'] += c
    s = sum(tot.values()) or 1
    return {k: f'{round(100 * v / s)}%' for k, v in tot.items()}


def main():
    import XW_firstplay_estimate as E
    steps = json.loads(PLAN.read_text(encoding='utf-8'))['steps']
    by = {}
    for sid, s in steps.items():
        if s.get('origin') != 'W21' and not (s.get('enabled') is False or s.get('reference_only')):
            by.setdefault(s.get('lands_in') or 'rest', []).append(sid)
    boot = set(json.load(open(HERE / 'XW_boot_steps.json', encoding='utf-8'))['steps'])
    boot.discard('bh-handoff')
    gap, todo = set(), list(boot)
    while todo:
        for d in steps.get(todo.pop(), {}).get('depends') or ():
            if d in steps and d not in boot and d not in gap and d != 'bh-handoff':
                gap.add(d)
                todo.append(d)
    defer = set(filter(None, os.environ.get('XW_EST_DEFER', '').split(',')))   # ids moved to 'rest' (what-if)
    for k in list(by):
        by[k] = [i for i in by[k] if i not in gap and i not in defer]
    doc = json.load(open(HERE / 'XW_sets.json', encoding='utf-8'))
    out = {'overlay_steps_by_set': {k: len(v) for k, v in by.items()},
           'deferred': sorted(defer), 'boot_gap': {'steps': sorted(gap), 'serial_s': round(lane(gap, steps, 1)), 'kinds': share(gap, steps)}}
    for name, cpus, free, wait in (('this_pc_16t_31gb', 16, 24, 5.6), ('pc_8t_16gb', 8, 11, 7.7)):
        boot_ov = lane(by.get('boot', []), steps, max(1, cpus // 4)) / 60
        w = max(wait, boot_ov)
        left = free - float(os.environ.get('XW_EST_RECOMPILE_GB', 6)) - (cpus // 4) * 2
        head = {'part_jobs': max(0, int(left // 4)), 's': w * 60}
        t, rows = 0.0, []
        for i, st in enumerate(s for s in doc['sets'] if 'walk_tiles' in s):
            ov = by.get(st['name'].split(':')[0].strip() if st['name'].startswith('Set') else '', []) or by.get(f'Set {i + 1}', [])
            st = dict(st, extra_s=dict(st.get('extra_s', {}), overlay=('G', lane(ov, steps, max(1, cpus // 2)))))
            s, crit, info = E.set_seconds(st, cpus, free, head if not rows else None, t)
            t += s
            rows.append({'set': i + 1, 'ready_min': round(t / 60, 1), 'critical': crit, 'overlay_steps': len(ov),
                         'overlay_lane_min': round(st['extra_s']['overlay'][1] / 60, 1), 'overlay_kinds': share(ov, steps)})
        out[name] = {'wait_before_play_min': round(w, 1), 'boot_overlay_min': round(boot_ov, 1),
                     'wait_if_boot_gap_not_dropped_min': round(max(wait, boot_ov + lane(gap, steps, max(1, cpus // 4)) / 60), 1),
                     'sets': rows}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
