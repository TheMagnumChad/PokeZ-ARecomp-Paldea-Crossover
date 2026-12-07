"""XN round 35: the SV opening-cast gaps as one layer -> private/xn-opening-cast-01 (NOT mounted). Static only.

SV poses: D:/Games/Paldea/temp/xn/opening-cast.tsv (read from the player's own SV scene files common_00xx_main_0.trsog and
the house's a_t01_i01 event/npc scenes). Member edits are applied to two bases, each written as its own tree:
  files      over rn-open-05 (TE chain: RN/RU/SI/SU/TE rows present)           -> xn-opening-cast-01/romfs
  vh         over the teaser stack (vp-overlays/vhn-g-84f11e411e + shared ek5) -> xn-opening-cast-01/vh/romfs
             (VH_EXTRA '<json>|vh'; RF-era rows only: the lawn, starters and the house fixes)
Edits (one ordered appearing-condition list per row, first match wins, the Fix 7 shape; stock rows untouched):
  Clavell npc_pld_ek_clavell_es   lawn 0090 (2482.3, 37.7, -749.0) while on(BEACH_0090) off(DEX_0090), else his 0088 spot
  starters (3 new Pokemon rows)   0090 lawn poses, on(BEACH_0090) off(DEX_0090) and only the one left over
                                  (FIRST 0 grass -> Quaxly, 1 fire -> Sprigatito, 2 water -> Fuecoco; SV's own pick logic)
  Nemona npc_pld_ek_nemona_pp     0125 (2390.3, 44.5, -773.2) while on(POCO_0100) off(CRY_0130), else at the ball (rn only)
  legend npc_pld_ek_cave_legend   0170 cliff top (2509.4, 77.3, -907.0) while on(CAVE_0140) off(TOP_0170) (rn only)
  Houndour x2 (0135 cave)         on(CRY_0130) off(CAVE_0140); x4 (0142 cliff path) on(CAVE_0140) off(HOUND_RESULT) (rn)
  house: downstairs Mom -> SV 0040 (-12.0, 0.0, -1.7) yaw 90; Clavell -> SV 0040 (0.0, 0.0, 0.6) yaw 180 (both bases)
Not placed (no flag marks the beat): Nemona 0120 (between 0100 and 0125) and 0180 (walk to the lighthouse, before 0185).

    XN_opening_cast.py            build in memory, self-check, print a summary
    XN_opening_cast.py --stage    write private/xn-opening-cast-01 (refuses an existing stage)
"""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGE = PRIV / 'xn-opening-cast-01'
BASES = {
    'files': [PRIV / 'rn-open-05/mods/ek5/romfs', PRIV / 'qm-pk-poco-nemona-01/mods/ek5/romfs',
              PRIV / 'qm-ok-ek5-open-01/romfs', PRIV / 'nr-ek5-house-01/romfs', PRIV / 'ek5-tf21/overlay/mods/ek5/romfs'],
    'vh': [PRIV / 'vp-overlays/vhn-g-84f11e411e/romfs', Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs')],
}
PL = 'world/ik_data/field/npc_spawner/placement_npc_spawner_data/placement_npc_spawner_data/placement_npc_spawner_data_array'
TR = ('world/ik_data/field/spawner_transform_data/placement_npc_spawner_transform/placement_npc_spawner_transform/'
      'placement_npc_spawner_transform_array')
PD = 'world/ik_data/field/pokemon/pokemon_data/pokemon_data/pokemon_data_array'
LEAF = 'world/ik_scene/field/area/{a}/sub_scene/{a}_ek_npc/{a}_ek_spawn_/{a}_ek_spawn{s}.trscn'
WORLD, HOUSE = 'p1_wrlv', 'p1_ekhm'

BEACH, DEX, FIRST = 'PLD_EK_S1_BEACH_0090', 'PLD_EK_S1_DEX_0090', 'WEVT_COMMON_0080_FIRST_POKEMON'
PP, CRY, FED, TOP, HOUND = ('PLD_EK_S1_POCO_0100', 'PLD_EK_S1_CRY_0130', 'PLD_EK_S1_CAVE_0140', 'PLD_EK_S1_TOP_0170',
                            'PLD_EK_S1_HOUND_RESULT')
DEG = math.radians


def on(f):
    return {'condition': 'flag_condition', 'op': 1, 'param': [f]}


def off(f):
    return {'condition': 'flag_condition', 'op': 2, 'param': [f]}


def work(v):
    return {'condition': 'work_condition', 'op': 1, 'param': [FIRST, v]}


# conditional spawners on existing rows: (row id, spawner (24 chars), xyz, yaw rad, conditions, bases)
MOVES = [
    ('npc_pld_ek_clavell_es', 'spawner_pld_xno_clawn_01', (2482.3, 37.74, -749.0), DEG(70), [on(BEACH), off(DEX)],
     ('files', 'vh')),
    ('npc_pld_ek_nemona_pp', 'spawner_pld_xno_nm125_01', (2390.3, 44.5, -773.2), DEG(0), [on(PP), off(CRY)], ('files',)),
    ('npc_pld_ek_cave_legend', 'spawner_pld_xno_lg170_01', (2509.4, 77.3, -907.0), DEG(-90), [on(FED), off(TOP)],
     ('files',)),
]
# new Pokemon NPC rows: (row id, spawner, encount id, dev, xyz, yaw rad, conditions, bases)
POKE = [
    ('npc_pld_xno_lawn_kusa', 'spawner_pld_xno_sgras_01', 'npc_pokemon_pld_xno_kusa', 906, (2480.3, 37.7, -747.3),
     DEG(70), [on(BEACH), off(DEX), work('1')], ('files', 'vh')),
    ('npc_pld_xno_lawn_mizu', 'spawner_pld_xno_swatr_01', 'npc_pokemon_pld_xno_mizu', 912, (2481.4, 37.7, -746.8),
     DEG(70), [on(BEACH), off(DEX), work('0')], ('files', 'vh')),
    ('npc_pld_xno_lawn_hono', 'spawner_pld_xno_sfire_01', 'npc_pokemon_pld_xno_hono', 909, (2482.5, 37.7, -746.3),
     DEG(70), [on(BEACH), off(DEX), work('2')], ('files', 'vh')),
]
HOUNDOUR = 'npc_pokemon_pld_xno_derubiru'
for i, (xyz, yaw) in enumerate([((2560.4, 27.4, -849.7), 80), ((2560.8, 27.4, -847.6), 130)]):
    POKE.append((f'npc_pld_xno_hdr_cave{i + 1}', f'spawner_pld_xno_hdc0{i + 1}_01', HOUNDOUR, 228, xyz, DEG(yaw),
                 [on(CRY), off(FED)], ('files',)))
for i, (xyz, yaw) in enumerate([((2501.3, 54.4, -884.6), 90), ((2502.4, 54.4, -884.7), -90),
                                ((2499.7, 54.4, -894.1), 120), ((2497.1, 54.4, -887.3), -45)]):
    POKE.append((f'npc_pld_xno_hdr_clif{i + 1}', f'spawner_pld_xno_hdt0{i + 1}_01', HOUNDOUR, 228, xyz, DEG(yaw),
                 [on(FED), off(HOUND)], ('files',)))
HOUSE_MOVES = {'spawner_pld_ek5_momdn_01': ((-12.0, 0.0, -1.7), DEG(90)),     # SV 0040 mama
               'spawner_pld_ek5_clvhm_01': ((0.0, 0.0, 0.6), DEG(180))}       # SV 0040 headteacher (-180)
POKE_DONOR = 'npc_pld_ek_beach_legend'
LEGEND_ENCOUNT = 'npc_pokemon_pld_ek_legend'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(base, member):
    for root in BASES[base]:
        p = Path('\\\\?\\' + str(root / member).replace('/', '\\'))
        if p.is_file():
            return p.read_bytes(), root
    raise FileNotFoundError(f'{base}: {member}')


def gate(entry, conds, i):
    e = copy.deepcopy(entry)
    e['id'] = f'id_{i}'
    e['element'] = [{'param': copy.deepcopy(conds)}]
    return e


def edit_placement(raw, base, schema, encode):
    v = schema.decode(raw)
    require(encode(schema, v) == raw, f'{base}: placement does not re-encode byte-identically')
    rows = {r['id']: (g['root'], r) for g in v['values'] for r in g['root']}
    done = []
    for rid, sp, _, _, conds, bases in MOVES:
        if base not in bases:
            continue
        require(rid in rows, f'{base}: row {rid} missing')
        r = rows[rid][1]
        old = r['appearingConditionList']
        first = gate(old[0], conds, 0)
        for s in first['spawnerObjectInfoList']:
            s['objectName'] = sp
        r['appearingConditionList'] = [first] + [dict(copy.deepcopy(c), id=f'id_{i + 1}') for i, c in enumerate(old)]
        done.append(rid)
    group, donor = rows[POKE_DONOR]
    require(donor['encountId'] == LEGEND_ENCOUNT, 'Pokemon donor row changed')
    for rid, sp, enc, _, _, _, conds, bases in POKE:
        if base not in bases:
            continue
        require(rid not in rows, f'{base}: {rid} already present')
        r = copy.deepcopy(donor)
        r['id'], r['encountId'] = rid, enc
        c = gate(donor['appearingConditionList'][0], conds, 0)
        for s in c['spawnerObjectInfoList']:
            s['objectName'] = sp
        r['appearingConditionList'] = [c]
        group.append(r)
        done.append(rid)
    out = encode(schema, v)
    require(schema.decode(out) == v, 'placement readback')
    return out, done


def edit_pokemon(raw, base, schema, encode):
    v = schema.decode(raw)
    require(encode(schema, v) == raw, f'{base}: pokemon_data does not re-encode byte-identically')
    hit = [(g['root'], r) for g in v['values'] if isinstance(g, dict) and 'root' in g for r in g['root']
           if r.get('id') == LEGEND_ENCOUNT] if 'values' in v else [(v['root'], r) for r in v['root']
                                                                 if r.get('id') == LEGEND_ENCOUNT]
    require(len(hit) == 1, f'{base}: legend encount row {len(hit)}')
    group, donor = hit[0]
    have = {r.get('id') for r in group}
    want = {}
    for _, _, enc, dev, _, _, _, bases in POKE:
        if base in bases:
            want[enc] = dev
    for enc, dev in want.items():
        require(enc not in have, f'{base}: {enc} already present')
        group.append(dict(copy.deepcopy(donor), id=enc, devNo=dev))
    out = encode(schema, v)
    require(schema.decode(out) == v, 'pokemon_data readback')
    return out, sorted(want)


def edit_leaf(raw, base, area, w, sw, S):
    tree = sw.parse(raw)
    require(sw.write(tree) == raw, f'{base}: {area} leaf does not round-trip')
    names = {S.name(o): o for o in tree['objects']}
    rows = []
    if area == HOUSE:
        for sp, (xyz, yaw) in HOUSE_MOVES.items():
            require(sp in names, f'{base}: {sp} missing')
            S.set_pose(names[sp], translation=list(xyz), rotation=(0.0, yaw, 0.0))
            rows.append((sp, list(xyz), [0.0, math.degrees(yaw), 0.0]))
        new = []
    else:
        donor = next(o for o in tree['objects'] if len(S.name(o)) == 24)
        new = [(sp, xyz, yaw) for _, sp, xyz, yaw, _, bases in MOVES if base in bases]
        new += [(sp, xyz, yaw) for _, sp, _, _, xyz, yaw, _, bases in POKE if base in bases]
        for sp, xyz, yaw in new:
            require(len(sp) == 24 and sp not in names, f'spawner {sp}')
            tree['objects'].append(w.spawner_clone(donor, sp, xyz, sp, rotation=(0.0, yaw, 0.0)))
    out = sw.write(tree)
    require(sw.parse(out) == tree, 'leaf readback')
    return out, rows, [(sp, list(xyz), [0.0, math.degrees(yaw), 0.0]) for sp, xyz, yaw in new]


def edit_transform(raw, moved, added, w, schema, encode):
    import struct
    f32 = lambda x: struct.unpack('<f', struct.pack('<f', float(x)))[0]   # noqa: E731
    v = schema.decode(raw)
    require(encode(schema, v) == raw, 'transform does not re-encode byte-identically')
    n = 0
    for g in v['values']:
        for r in g['root']:
            for name, xyz, deg in moved:
                if r['Name'] == name:
                    r['Position'] = dict(zip('XYZ', map(f32, xyz)))
                    r['Rotation'] = dict(zip('XYZ', map(f32, deg)))
                    n += 1
    require(n >= len(moved), f'transform rows moved {n}')
    mid = encode(schema, v)
    out = w.build_transform(added, base=mid)[0] if added else mid
    return out, n


def build():
    import W4_scene_write as sw
    import W6C_scene as S
    import W6C_build as w
    from W9_flat import Schema
    from W9_flat_write import encode
    sch = {k: Schema(w._za(m + '.bfbs')) for k, m in (('pl', PL), ('tr', TR), ('pd', PD))}
    trees, report = {}, {}
    for base in BASES:
        files, rep = {}, {}
        raw, src = read(base, PL + '.bin')
        files[PL + '.bin'], rep['placement_rows'] = edit_placement(raw, base, sch['pl'], encode)
        rep['placement_from'] = str(src)
        raw, src = read(base, PD + '.bin')
        files[PD + '.bin'], rep['encounts'] = edit_pokemon(raw, base, sch['pd'], encode)
        rep['pokemon_data_from'] = str(src)
        moved, added = [], []
        for area in (WORLD, HOUSE):
            raw, src = read(base, LEAF.format(a=area, s='_0'))
            twin, _ = read(base, LEAF.format(a=area, s=''))
            require(twin == raw, f'{base}: {area} leaf twins differ')
            out, mv, ad = edit_leaf(raw, base, area, w, sw, S)
            files[LEAF.format(a=area, s='')] = files[LEAF.format(a=area, s='_0')] = out
            moved += mv
            added += ad
        raw, src = read(base, TR + '.bin')
        files[TR + '.bin'], rep['transform_rows_moved'] = edit_transform(raw, moved, added, w, sch['tr'], encode)
        rep['transform_from'] = str(src)
        rep['spawners_added'] = [a[0] for a in added]
        trees[base], report[base] = files, rep
    return trees, report


def stage():
    trees, report = build()
    require(not STAGE.exists(), f'{STAGE} exists')
    doc = {'kind': 'xn-opening-cast', 'native_verified': False, 'report': report, 'files': {}, 'variants': {'vh': {}}}
    for base, files in trees.items():
        root = STAGE / 'romfs' if base == 'files' else STAGE / base / 'romfs'
        rows = doc['files'] if base == 'files' else doc['variants'][base]
        for m, b in files.items():
            t = root / m
            t.parent.mkdir(parents=True, exist_ok=True)
            with open('\\\\?\\' + str(t).replace('/', '\\'), 'xb') as f:
                f.write(b)
            rows[m] = {'sha256': sha(b), 'bytes': len(b)}
    (STAGE / 'xn-opening-cast.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return {b: len(f) for b, f in trees.items()}


if __name__ == '__main__':
    if sys.argv[1:] == ['--stage']:
        print(json.dumps(stage()))
    else:
        _, rep = build()
        print(json.dumps(rep, indent=1)[:3000])
