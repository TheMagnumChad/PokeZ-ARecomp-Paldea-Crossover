"""VT3: Compass trainer teams as a VX candidate layer (R7 patch rule: rows, never whole copies).

Why: the shared build mounts w6t-paldea-trainers = W6T STOCK profile (plain Violet teams), and ek5 shadows its
trdata anyway (VX R7). W6T's Compass build w6t-c-ds01-t1-r2-tf22 uses the SAME trids, the same W6C base and the
same tf20/21/22 fix level, so Compass teams are only trdata rows: upsert every W6T row (Compass row where W6T
converted the Compass team, stock row for the 40 trainers Compass' regional forms make W6T skip) onto proven:current.
Battle rows (trainer_btl_data_global) hold ids/court/battle type only and are identical for shared trainers.

  python VT3_w6t_compass.py --dry      row differences, Area One teams, btl check (read-only)
  python VT3_w6t_compass.py --build    writes private/vt3-w6t-compass-01/vxpatch/<rel>.json and
                                       temp/vt/VX_candidates-vt3.json (registry COPY; VX_candidates.json untouched)
Ingest stays a lead step (VX tooling), e.g. like W12_03c_downstream.candidate.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VX_candidates as vx  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
REL = 'world/ik_data/trainer/trdata/trdata_array.bin'
BTL = 'ik_event/bin/event_trainer_battle_data/trainer_btl_data_global.bin'
COMPASS = PRIVATE / 'w6t-c-ds01-t1-r2-tf22/overlay/mods/w6t-paldea-trainers-compass/romfs'
STOCK = PRIVATE / 'w6t-ds01-t1-r2-tf22/overlay/mods/w6t-paldea-trainers/romfs'
MERGE = PRIVATE / 'vx-proven-merge-02/romfs'
NAME = 'vt3-w6t-compass-01'
OUT = PRIVATE / NAME / 'vxpatch'
REG = Path('D:/Games/Paldea/temp/vt/VX_candidates-vt3.json')
W6T = 'paldea_w6t_'


def rows(body):
    codec = vx.codec_for(REL)
    tree = codec.decode(body)
    out = {}
    for r in vx._tables().groups_of(tree)[0]:
        r = {k: v for k, v in r.items() if k != '_k'}
        out[r['trid']] = r
    return out


def team(r):
    return ' '.join(f"{p.get('devId')}:{p.get('level')}" for i in range(1, 7)
                    for p in [r.get(f'poke{i}') or {}] if str(p.get('devId', 'DEV_NULL')) not in ('DEV_NULL', '0'))


def plan():
    comp, stock = rows((COMPASS / REL).read_bytes()), rows((STOCK / REL).read_bytes())
    w6t = {k: v for k, v in stock.items() if k.startswith(W6T)}
    upsert = {k: comp.get(k, v) for k, v in w6t.items()}
    changed = [k for k in w6t if k in comp and comp[k] != w6t[k]]
    assert all(k.startswith(W6T) for k in upsert) and len(upsert) == len(w6t)
    return comp, w6t, upsert, changed


def dry():
    comp, w6t, upsert, changed = plan()
    only_compass = [k for k in comp if k.startswith(W6T) and k not in w6t]
    print(f'W6T stock rows {len(w6t)}; Compass rows {sum(k.startswith(W6T) for k in comp)}; '
          f'rows whose team/levels change {len(changed)}; Compass-only trids {len(only_compass)} (must be 0)')
    if MERGE.joinpath(REL).is_file():
        m = rows((MERGE / REL).read_bytes())
        lost = [k for k in m if k.startswith(W6T) and k not in upsert]
        print(f'vx-proven-merge-02 W6T rows {sum(k.startswith(W6T) for k in m)}; missing from this patch {len(lost)}'
              ' (0 = safe to declare this layer "before" vx-proven-merge-02)')
    man = json.loads((STOCK.parent.parent.parent / 'overlay-manifest.json').read_text(encoding='utf-8'))
    for t in man['trainers']:
        if t['sv_id'].startswith('area01_'):
            k = t['trid']
            print(f"  {t['sv_id']}: stock [{team(w6t[k])}] -> patch [{team(upsert[k])}]")
    s, c = (STOCK / BTL).read_bytes(), (COMPASS / BTL).read_bytes()
    import W6C_flat as FL
    def key(b):  # stock donor rows can be undecodable (same try as W6T.build_btl.name_of); W6T rows decode
        out = set()
        for i in range(len(FL._rows(b))):
            try:
                t = FL.row_tree(b, i, depth=1)
            except ValueError:
                continue
            if str(t.get('s1', '')).startswith(W6T):
                out.add(tuple(t.get(f) for f in ('s0', 's1', 's2', 's12')))
        return out
    ks, kc = key(s), key(c)
    print(f'btl rows stock {len(ks)} compass {len(kc)}; compass rows not in stock {len(kc - ks)} (0 = no btl patch needed)')
    print("Compass-only trids e.g.", only_compass[:3])


def build():
    _, _, upsert, changed = plan()
    target = OUT / (REL + '.json')
    if target.exists():
        raise SystemExit(f'{target} exists; new label instead')
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps({'upsert': list(upsert.values()), 'delete': []}, default=str), encoding='utf-8')
    reg = json.loads(vx.LIST.read_bytes())
    reg['layers'][NAME] = {'roots': [], 'patches': f'{NAME}/vxpatch'}
    reg['rules'][NAME] = {'before': ['vx-proven-merge-02']}
    REG.write_text(json.dumps(reg, indent=1), encoding='utf-8')
    (PRIVATE / NAME / 'manifest.json').write_text(json.dumps({
        'kind': 'vt3-w6t-compass', 'source_compass': str(COMPASS), 'source_stock': str(STOCK),
        'rows': len(upsert), 'compass_changed_rows': len(changed), 'base': 'proven:current'}, indent=1), encoding='utf-8')
    print(target)


if __name__ == '__main__':
    build() if '--build' in sys.argv else dry()
