"""XW r35 item 4: best case for "walk out of the house into Cabo Poco with the story", minutes after game start
(static). Walk-out = every input of the first outdoor scene built, then one publish (90 s G):
  opening top   te-te 146 s M (x1.4 on 8t), run at game start: te-nr..te-pk in the boot set (XW_boot_chain.patch)
  starters      the Set 1 W12 lane (XW_firstplay_estimate --sets w12_s: 202 s, first-area species); w16-extract in
                the boot set on 16t (free there), at game start on 8t (90 s B x1.4 before the port)
  ground        the Set 1 world lane (--sets world_s: 136 s / 362 s) + xa-nav-set1 + xu-terrain-first
Step figures: the timing jobs' results (D:/Games/Paldea/temp/xw/timing/<job>.json, XW_time-*-spec.json) when present,
else the plan figure (marked plan). r34's Set 1 model added the publish twice for steps behind the world lane (the
sets-model time already holds it): today's walk-out was 9.9 / 14.5, not 11.4 / 16.0.
  XW_walkout.py     prints the table, writes D:/Games/Paldea/temp/xw/r35/walkout.json
"""
import json
from pathlib import Path

TIMING = Path('D:/Games/Paldea/temp/xw/timing')
PLAN = {'xu-terrain-first': 300, 'xa-nav-set1': 5, 'te-te': 146}
PC = {'16t': {'f': 1.0, 'wait': 6.0, 'world': 136, 'w12': 202, 'w16': 0},       # wait: XW_boot_lever chain-to-pk(+w16)
      '8t': {'f': 1.4, 'wait': 7.7, 'world': 362, 'w12': 202, 'w16': 90}}       # 8t: w16 stays out of boot (+1.0 min)
PUBLISH = 90


def measured(step):
    p = TIMING / f'{step}.json'
    if p.is_file():
        return json.loads(p.read_text(encoding='utf-8')).get('step_s'), 'M'
    return PLAN.get(step), 'plan'


def walk(pc, terrain_s=None):
    c = PC[pc]
    t_s, t_k = (terrain_s, 'what-if') if terrain_s is not None else measured('xu-terrain-first')
    nav, _ = measured('xa-nav-set1')
    lanes = {'opening top (te-te)': PLAN['te-te'] * c['f'],
             'starters (w16 + W12 lane)': c['w16'] * c['f'] + c['w12'],
             'ground (world + nav + terrain)': c['world'] + max(nav * c['f'], t_s * c['f'])}
    crit = max(lanes, key=lanes.get)
    return {'lanes_min': {k: round(v / 60, 1) for k, v in lanes.items()}, 'critical': crit, 'terrain': t_k,
            'walk_out_min': round((lanes[crit] + PUBLISH) / 60, 1), 'wait_before_play_min': c['wait']}


def main():
    res = {pc: {'as_planned': walk(pc), 'terrain_free': walk(pc, 0)} for pc in PC}
    Path('D:/Games/Paldea/temp/xw/r35/walkout.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
