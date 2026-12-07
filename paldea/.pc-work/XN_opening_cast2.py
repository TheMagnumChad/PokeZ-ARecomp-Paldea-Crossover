"""XN round 36: xn-opening-cast-02 = xn-opening-cast-01 (XN_opening_cast.py, reused unchanged) + the house as SV has it
+ Nemona's two mid-walk beats. Static only; writes private/xn-opening-cast-02 (NOT mounted; refuses an existing stage).

House (both bases, files + vh):
  * no upstairs Mom (our invention; SV wakes the player alone): row npc_pld_ek_mom_up, its spawner
    spawner_pld_ek5_momup_01 (p1_ekhm leaf twins) and its transform row are removed; her talk row is dropped and its
    0030 wake branch (off DOORBELL: 0030 mama_01..08 + system_01, set BEDROOM + DOORBELL) becomes the first branch of
    downstairs Mom's row, spoken by npc_pld_ek_mom.
  * Mom npc_pld_ek_mom: id_0 off(PLD_EK_S1_DOORBELL) -> SV 0025 spot (-15.2, 0.0, -4.7) yaw -94 (new spawner
    spawner_pld_xno_mom25_01); else her existing spawner, which -01 already puts at SV 0040 (-12.0, 0.0, -1.7) yaw 90.
    DOORBELL is set by the 0030 wake, so 0025 holds until the doorbell and 0040 from then on (SV's order).
Nemona (files base, the TE chain):
  * npc_pld_ek_nemona_pp: id_0 on(POCO_0100) off(PLD_EK_S1_PATH_0120) -> SV 0120 (2389.96, 42.88, -763.28) yaw 0,
    then -01's 0125 entry, then the ball spot.
  * npc_pld_ek_nemona_lh: id_0 on(TOP_0170) off(PLD_EK_S1_WALK_0180) -> SV 0180 (2552.82, 78.38, -916.71) yaw -50.4,
    else the lighthouse.
  * contacts (XG first-visit format, kind-5 rows + 'contact' position boxes, merged onto the EFFECTIVE tables by
    XG_visit_merge.merge / XG_vh_visit.vh_merge; never whole files): SV's own trigger objects
      pos_event_common_0120 (2388.76, 43.25, -761.15) box 13 x 2 m (SV), 4 m tall here   -> set PATH_0120 (needs POCO)
      pos_event_common_0180 (2563.56, 83.0, -923.23) SV round shape r=17 -> 3 inscribed boxes, 6 m tall -> set WALK_0180
    -> private/xn-opening-cast-02/contacts/{contact.json, manifest.json}
New flags (W7 / cv-sidecar registration; until registered the contacts never set them): PLD_EK_S1_PATH_0120,
PLD_EK_S1_WALK_0180.
Also d110-row.json: the lighthouse stopper DemoPlay row as data (not mounted: d110 is not converted).

    XN_opening_cast2.py            build in memory + self-checks
    XN_opening_cast2.py --stage    write private/xn-opening-cast-02
"""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XN_opening_cast as X  # noqa: E402

STAGE = X.PRIV / 'xn-opening-cast-02'
DOORBELL, PP, TOP = 'PLD_EK_S1_DOORBELL', X.PP, X.TOP
PATH120, WALK180 = 'PLD_EK_S1_PATH_0120', 'PLD_EK_S1_WALK_0180'
NEW_FLAGS = [PATH120, WALK180]
MOM_UP, MOM = 'npc_pld_ek_mom_up', 'npc_pld_ek_mom'
MOMUP_SP, MOMDN_SP, MOM25_SP = 'spawner_pld_ek5_momup_01', 'spawner_pld_ek5_momdn_01', 'spawner_pld_xno_mom25_01'
MOM25 = ((-15.2, 0.0, -4.7), math.radians(-94))
MAP = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
X.MOVES += [
    ('npc_pld_ek_nemona_pp', 'spawner_pld_xno_nm120_01', (2389.96, 42.88, -763.28), 0.0, [X.on(PP), X.off(PATH120)],
     ('files',)),
    ('npc_pld_ek_nemona_lh', 'spawner_pld_xno_nm180_01', (2552.82, 78.38, -916.71), -0.8793667,
     [X.on(TOP), X.off(WALK180)], ('files',)),
]
CONTACTS = [  # (box name, flag, conditions besides off(flag), [(xyz, size)])
    ('pos_pld_xno_ev0120_0000', PATH120, [PP], [((2388.762, 43.246, -761.151), [13.0, 4.0, 2.0])]),
] + [(f'pos_pld_xno_ev0180_{i:04}', WALK180, [TOP],
      [((2563.564, 83.0, -923.230), [34 * math.cos(a), 6.0, 34 * math.sin(a)])])
     for i, a in enumerate((math.pi / 8, math.pi / 4, 3 * math.pi / 8))]
_edit_placement, _edit_leaf, _edit_transform = X.edit_placement, X.edit_leaf, X.edit_transform


def require(ok, why):
    if not ok:
        raise ValueError(why)


def edit_placement(raw, base, schema, encode):
    out, done = _edit_placement(raw, base, schema, encode)
    v = schema.decode(out)
    hit = [(g['root'], r) for g in v['values'] for r in g['root'] if r['id'] in (MOM_UP, MOM)]
    require(sorted(r['id'] for _, r in hit) == [MOM, MOM_UP], f'{base}: Mom rows {[r["id"] for _, r in hit]}')
    for group, r in hit:
        if r['id'] == MOM_UP:
            group.remove(r)
            continue
        old = r['appearingConditionList']
        require([s['objectName'] for e in old for s in e['spawnerObjectInfoList']] == [MOMDN_SP], 'Mom row changed')
        first = X.gate(old[0], [X.off(DOORBELL)], 0)
        first['spawnerObjectInfoList'][0]['objectName'] = MOM25_SP
        r['appearingConditionList'] = [first] + [dict(copy.deepcopy(c), id=f'id_{i + 1}') for i, c in enumerate(old)]
    out = encode(schema, v)
    require(schema.decode(out) == v, 'placement readback')
    return out, done + [f'-{MOM_UP}', f'{MOM}:0025']


def edit_leaf(raw, base, area, w, sw, S):
    out, rows, new = _edit_leaf(raw, base, area, w, sw, S)
    if area != X.HOUSE:
        return out, rows, new
    tree = sw.parse(out)
    names = {S.name(o): o for o in tree['objects']}
    require(MOMUP_SP in names and MOMDN_SP in names and MOM25_SP not in names, f'{base}: house spawners')
    tree['objects'].remove(names[MOMUP_SP])
    xyz, yaw = MOM25
    tree['objects'].append(w.spawner_clone(names[MOMDN_SP], MOM25_SP, xyz, MOM25_SP, rotation=(0.0, yaw, 0.0)))
    out = sw.write(tree)
    require(sw.parse(out) == tree, 'house leaf readback')
    return out, rows, new + [(MOM25_SP, list(xyz), [0.0, math.degrees(yaw), 0.0])]


def edit_transform(raw, moved, added, w, schema, encode):
    out, n = _edit_transform(raw, moved, added, w, schema, encode)
    v = schema.decode(out)
    gone = 0
    for g in v['values']:
        keep = [r for r in g['root'] if r['Name'] != MOMUP_SP]
        gone += len(g['root']) - len(keep)
        g['root'] = keep
    require(gone >= 1, 'upstairs Mom transform row not found')
    out = encode(schema, v)
    require(schema.decode(out) == v, 'transform readback')
    return out, n


X.edit_placement, X.edit_leaf, X.edit_transform = edit_placement, edit_leaf, edit_transform


def replace_rows(original, edits):
    """Trigger table with rows replaced (edits {index: row}) or dropped ({index: None}); the original bytes stay one
    untouched block (as W6C_trigger.append), only the row vector changes."""
    import W6C_flat as F
    import W6C_trigger as T
    from W9_flat_write import Builder
    positions = F._rows(original)
    b = Builder(max(1 << 16, 2 * len(original)))
    b.prepend_raw(original, 8)
    base = b.offset()
    vec, fresh = [], {}
    for i, p in enumerate(positions):
        if i not in edits:
            vec.append(base - p)
        elif edits[i] is not None:
            fresh[i] = emit = T.emit_row(b, edits[i])
            vec.append(emit)
    out = b.finish(b.table(1, [(0, 'offset', b.vector_of_offsets(vec))]))
    shift = len(out) - base
    require(out[shift:shift + len(original)] == original and not shift % 8, 'original trigger bytes moved')
    want = [edits.get(i, r) for i, r in enumerate(T.rows(original)) if edits.get(i, r) is not None]
    require(T.rows(out) == want, 'trigger rows did not read back')
    return out


def edit_trigger(raw, base):
    import W6C_trigger as T
    rows = T.rows(raw)
    at = {r['params'][0]: i for i, r in enumerate(rows) if r['kind'] == 1 and r['params']}
    up, dn = rows[at[MOM_UP]], rows[at[MOM]]
    wake = copy.deepcopy(up['branches'][0])
    require(wake['conds'] == [[{'name': 'flag_condition', 'op': 2, 'params': [DOORBELL]}]]
            and [c['code'] for c in wake['cmds'][0]] == [3, 8, 8], f'{base}: upstairs Mom wake branch changed')
    for c in wake['cmds'][0]:
        if c['code'] == 3:
            require(c['params'][0] == MOM_UP, 'wake speaker')
            c['params'][0] = MOM
    new = dict(copy.deepcopy(dn), branches=[wake] + copy.deepcopy(dn['branches']))
    return replace_rows(raw, {at[MOM_UP]: None, at[MOM]: new})


def contacts():
    boxes, rows = [], []
    for name, flag, need, geo in CONTACTS:
        (xyz, size), = geo
        boxes.append({'name': name, 'kind': 'contact', 'xyz': list(xyz), 'size': size, 'rot': [0, 0, 0]})
        conds = [[{'name': 'flag_condition', 'op': 2, 'params': [flag]}]] + \
            [[{'name': 'flag_condition', 'op': 1, 'params': [f]}] for f in need]
        rows.append({'kind': 5, 'params': [name], 'branches': [
            {'conds': conds, 'cmds': [[{'code': 8, 'params': [flag, 'TRUE']}]]}]})
    return {'mounted': False, 'boxes': boxes, 'rows': rows, 'story_completion_commands': [],
            'source': 'SV pre_start pos_event_common_0120 / _0180 (CollisionComponent box 13x2x2; round r=17 h=1)'}


def d110_row():
    return {'mounted': False, 'status': 'data only; needs the d110 demo conversion (SU_demo-style, ids svd110a/svd110b) '
            'and UV host gate (UV_merge.md) before it can be bound',
            'sv': 'stopper_legend_0100 -> legend_0100 -> PLAY_DEMO("d110", true, false) (temp/si/ev-legend_0100.txt)',
            'row': {'kind': 5, 'params': ['<UV lighthouse outer door contact (uv_lhouse_a)>'], 'branches': [
                {'conds': [[{'name': 'flag_condition', 'op': 2, 'params': ['PLD_EK_S1_LH_0185']}]],
                 'cmds': [[{'code': 22, 'params': ['DemoPlay', 'svd110<ed>']}]]}]},
            'after_0185': 'no row: the regular lighthouse room request (UV gate) runs'}


def build():
    import W6C_build as w
    trees, report = X.build()
    for base in trees:
        raw, src = X.read(base, MAP)
        trees[base][MAP] = edit_trigger(raw, base)
        report[base]['trigger_from'] = str(src)
    return trees, report


def floor_check():
    import DU_interiors as du
    import EK5_stage as E
    from W4Z_area_zero import surface_y
    tri = du.geometry(E.ROOM)[3]
    x, y, z = MOM25[0]
    f = surface_y(tri, x, z, y + 1)
    require(f is not None and abs(f - y) <= 0.2, f'Mom 0025 floor {f}')
    return round(f, 3)


def merge_check(trees):
    import XG_visit_merge as M
    from W9_archive import Game
    data = contacts()
    with Game('za') as g:
        reg = g.read_required(M.REG)
    eff = {M.MAP: trees['files'][MAP], M.REG: reg}
    out = M.merge(eff.__getitem__, data)
    require(set(out) == {M.MAP, M.REG} and not M.merge(out.__getitem__, data), 'contact merge not idempotent')
    return len(data['rows'])


def stage():
    trees, report = build()
    require(not STAGE.exists(), f'{STAGE} exists')
    doc = {'kind': 'xn-opening-cast', 'revision': '02', 'over': 'xn-opening-cast-01 builder', 'new_flags': NEW_FLAGS,
           'native_verified': False, 'report': report, 'files': {}, 'variants': {'vh': {}}}
    for base, files in trees.items():
        root = STAGE / 'romfs' if base == 'files' else STAGE / base / 'romfs'
        rows = doc['files'] if base == 'files' else doc['variants'][base]
        for m, b in files.items():
            t = root / m
            t.parent.mkdir(parents=True, exist_ok=True)
            with open('\\\\?\\' + str(t).replace('/', '\\'), 'xb') as f:
                f.write(b)
            rows[m] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    (STAGE / 'contacts').mkdir()
    raw = json.dumps(contacts(), indent=2).encode()
    with open(STAGE / 'contacts' / 'contact.json', 'xb') as f:
        f.write(raw)
    with open(STAGE / 'contacts' / 'manifest.json', 'x', encoding='utf-8') as f:
        json.dump({'kind': 'xg_visit_contacts', 'member': 'contact.json', 'sha256': hashlib.sha256(raw).hexdigest()}, f,
                  indent=2)
    with open(STAGE / 'd110-row.json', 'x', encoding='utf-8') as f:
        json.dump(d110_row(), f, indent=1)
    with open(STAGE / 'xn-opening-cast.json', 'x', encoding='utf-8') as f:
        json.dump(doc, f, indent=1)
    return {b: len(f) for b, f in trees.items()}


if __name__ == '__main__':
    if sys.argv[1:] == ['--stage']:
        print(json.dumps(stage()))
    else:
        trees, rep = build()
        print('mom 0025 floor', floor_check(), '| contact rows merged', merge_check(trees))
        for b, r in rep.items():
            print(b, len(trees[b]), 'members;', r['placement_rows'])
