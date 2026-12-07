"""MA: add the three composition steps to W21_steps.json (idempotent, textual, like LB_apply_steps.py).

  if-picker-ij  IF picker-03 = picker restaged on IJ item_data + IJ text rows merged (MA_if_picker3.py)
  ma-compose    compose-01 + price-01: row-level union of trigger/talk tables, one regenerated event_ik, merged shops
  ma-house      house-01: JY's p1_ekhm link re-applied over KA's bedroom root scenes
bh-handoff gains the three as dependencies. Run: python -B MA_apply_steps.py
"""
import json
from pathlib import Path

import LB_apply_steps as lb

STEPS = lb.STEPS
NEW = [
    lb.step('if-picker-ij', 'IF', 'Recipe picker restaged on IJ (picker-03; resolves IF/IJ)',
            ['MA_if_picker3.py', 'stage'], ['if-picker', 'ij-tms'], [lb.out('IF/picker-03')],
            check=['MA_if_picker3.py', 'check']),
    lb.step('ma-compose', 'MA', 'Composed tables: trigger/talk union, merged event_ik, shops, prices (compose-01)',
            ['MA_compose.py', 'stage'], ['hm-shops', 'ij-tms', 'kb-raid-02', 'jy-story'],
            [lb.out('ma/compose-01'), lb.out('ma/price-01')], check=['MA_compose.py', 'check']),
    lb.step('ma-house', 'MA', 'House root scenes: JY link over KA bedroom (house-01; resolves JY/KA)',
            ['MA_house.py', 'stage'], ['jy-story', 'ka-house', 'kn-rooms'], [lb.out('ma/house-01')],
            check=['MA_house.py', 'check']),
]


def main():
    raw = STEPS.read_bytes().decode('utf-8')
    doc = json.loads(raw)
    if 'ma-compose' in {s['id'] for s in doc['steps']}:
        print('already applied')
        return
    lines = raw.split('\r\n')
    cut = lb.chunks(lines)
    s, e = cut['bh-handoff']
    body = '\r\n'.join(lines[s:e])
    marker = '"hl-olive"]'
    assert body.count(marker) == 1, 'bh-handoff depends tail not found'
    new = body.replace(marker, '"hl-olive", ' + ', '.join(json.dumps(r['id']) for r in NEW) + ']')
    add = [x for r in NEW for x in (*lb.fmt(r), '')]
    lines[s:e] = [*new.split('\r\n'), *add]
    out = '\r\n'.join(lines)
    ids = [x['id'] for x in json.loads(out)['steps']]
    assert len(ids) == len(set(ids))
    STEPS.write_bytes(out.encode('utf-8'))
    print(f'steps {len(doc["steps"])} -> {len(ids)}')


if __name__ == '__main__':
    main()
