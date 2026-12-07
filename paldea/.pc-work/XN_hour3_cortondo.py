"""XN round 38: Cortondo as SV has it, as layer xn-hour3-cortondo-01 over the gym stack the release install merges
(EY production = W25_combined -> ET -> PG; retained specimen chatgpt/ET/r1/effective/stock-production, XG38
victory-road-38.md). Static only. Table data, no event script (VX contract: nothing to compose).

SV (player's Violet scenes) vs that stack:
  receptionist  SV room a_t03_g01 (gym interior, port area p1_dg01) local (0, 0, -11.8), tr0920_staffm; stack: W25b
                npc_pld_w25_mushi_reception OUTSIDE beside the leader with SV's 010/030 lines. KEPT (moving it needs an
                NPC spawner leaf in the DU room area: not in this layer).
  staff         SV gym_mushi_020 instructor (1358.66, 108.98, -1778.73): stack already there with the 020 lines. KEPT.
  trainers      SV places gym_mushi_01 / _02 only (020 npc group, the two gates): stack already at SV's gates.
                gym_mushi_03 (Scatterbug, Lv13) has no SV placement in the Violet course/room scenes. KEPT (interim).
  Katy          SV gym_mushi_040 (after the test): (1436.30, 117.85, -1697.22) yaw 170 deg, her Vivillon (SV species
                666 form 18) at (1436.68, 119.20, -1698.36) yaw -45 deg. Stack: DK leader row at the exterior door anchor,
                always shown. CHANGED: her spawner moves to SV's spot and she shows on CROSSOVER_SV_GYMTEST_MUSHI_PASSED
                (SV: she appears at the goal when the test is cleared; PG already gates her battle on the pass);
                Vivillon added as a Pokemon NPC with the same condition (W25b Sunflora row as donor).
    XN_hour3_cortondo.py                     build over the retained ET stage in memory + checks
    XN_hour3_cortondo.py --stage             write private/xn-hour3-cortondo-01 (reference tables + manifest)
    XN_hour3_cortondo.py --dry-check <ctl>   W25M_run --check on the control with this layer hooked after PG's mount
    XN_hour3_cortondo.py --run <ctl>         lead slot: W25M_run with this layer hooked after PG's mount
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
ET = PRIV / 'chatgpt/ET/r1/effective/stock-production'
STAGE = PRIV / 'xn-hour3-cortondo-01'
PASSED = 'CROSSOVER_SV_GYMTEST_MUSHI_PASSED'
KATY, KATY_SP = 'npc_pld_w6t_dk_gym_mushi_leader_01', 'spawner_pld_dkl_00000000'
KATY_XYZ, KATY_YAW = (1436.30, 117.847, -1697.216), 170.0
VIV = ('npc_pld_xnc_mushi_vivillon', 'spawner_pld_xnc_viv40_01', 'npc_pokemon_pld_xnc_bibiyon', 666, 18,
       (1436.678, 119.197, -1698.356), -45.0)
PK_DONOR, PD_DONOR = 'npc_pld_w25_kusa_pk_001', 'npc_pokemon_pld_w25_dev_kimawari'
PL = 'world/ik_data/field/npc_spawner/placement_npc_spawner_data/placement_npc_spawner_data/placement_npc_spawner_data_array.bin'
TR = ('world/ik_data/field/spawner_transform_data/placement_npc_spawner_transform/placement_npc_spawner_transform/'
      'placement_npc_spawner_transform_array.bin')
PD = 'world/ik_data/field/pokemon/pokemon_data/pokemon_data/pokemon_data_array.bin'
LEAF = ('world/ik_scene/field/area/p1_wrld/sub_scene/p1_wrld_w25_npc/p1_wrld_placement_npc_spawner_w25_02_03_/'
        'p1_wrld_placement_npc_spawner_w25_02_03{s}.trscn')
COND = [{'condition': 'flag_condition', 'op': 1, 'param': [PASSED]}]


def require(ok, why):
    if not ok:
        raise ValueError(f'XN hour3: {why}')


def merge(read):
    """{member: bytes} over a base where read(member) -> bytes."""
    import struct
    import W4_scene_write as sw
    import W6C_build as w
    import W6C_scene as SC
    import XN_opening_cast as X
    from W9_flat import Schema
    from W9_flat_write import encode
    f32 = lambda x: struct.unpack('<f', struct.pack('<f', float(x)))[0]  # noqa: E731
    out = {}
    sch = Schema(w._za(PL[:-4] + '.bfbs'))
    v = sch.decode(read(PL))
    require(encode(sch, v) == read(PL), 'placement does not re-encode')
    rows = {r['id']: (g['root'], r) for g in v['values'] for r in g['root']}
    require(KATY in rows and PK_DONOR in rows and VIV[0] not in rows, 'placement rows')
    k = rows[KATY][1]
    require(len(k['appearingConditionList']) == 1 and
            [s['objectName'] for s in k['appearingConditionList'][0]['spawnerObjectInfoList']] == [KATY_SP], 'Katy row')
    k['appearingConditionList'] = [X.gate(k['appearingConditionList'][0], COND, 0)]
    group, d = rows[PK_DONOR]
    r = copy.deepcopy(d)
    r['id'], r['encountId'] = VIV[0], VIV[2]
    e = X.gate(d['appearingConditionList'][0], COND, 0)
    for s in e['spawnerObjectInfoList']:
        s['objectName'] = VIV[1]
    r['appearingConditionList'] = [e]
    group.append(r)
    out[PL] = encode(sch, v)
    psch = Schema(w._za(PD[:-4] + '.bfbs'))
    pv = psch.decode(read(PD))
    require(encode(psch, pv) == read(PD), 'pokemon_data does not re-encode')
    hits = [(g['root'], x) for g in pv['values'] for x in g['root'] if x.get('id') == PD_DONOR]
    require(len(hits) == 1 and not any(x.get('id') == VIV[2] for g in pv['values'] for x in g['root']), 'pokemon_data')
    hits[0][0].append(dict(copy.deepcopy(hits[0][1]), id=VIV[2], devNo=VIV[3], formNo=VIV[4]))
    out[PD] = encode(psch, pv)
    tsch = Schema(w._za(TR[:-4] + '.bfbs'))
    tv = tsch.decode(read(TR))
    require(encode(tsch, tv) == read(TR), 'transform does not re-encode')
    n = 0
    for g in tv['values']:
        for t in g['root']:
            if t['Name'] == KATY_SP:
                t['Position'] = dict(zip('XYZ', map(f32, KATY_XYZ)))
                t['Rotation'] = dict(zip('XYZ', map(f32, (0.0, KATY_YAW, 0.0))))
                n += 1
    require(n >= 1, 'Katy transform row')
    out[TR] = w.build_transform([(VIV[1], list(VIV[5]), [0.0, VIV[6], 0.0])], base=encode(tsch, tv))[0]
    leaf = read(LEAF.format(s=''))
    require(read(LEAF.format(s='_0')) == leaf, 'W25 leaf twins differ')
    tree = sw.parse(leaf)
    names = {SC.name(o) for o in tree['objects']}
    require(len(VIV[1]) == 24 and VIV[1] not in names, 'Vivillon spawner')
    donor = next(o for o in tree['objects'] if len(SC.name(o)) == 24)
    tree['objects'].append(w.spawner_clone(donor, VIV[1], VIV[5], VIV[1], rotation=(0.0, math.radians(VIV[6]), 0.0)))
    out[LEAF.format(s='')] = out[LEAF.format(s='_0')] = sw.write(tree)
    return out


def checks(out):
    import W6C_build as w
    from W9_flat import Schema
    pv = Schema(w._za(PL[:-4] + '.bfbs')).decode(out[PL])
    rows = {r['id']: r for g in pv['values'] for r in g['root']}
    for rid in (KATY, VIV[0]):
        c = rows[rid]['appearingConditionList']
        require(len(c) == 1 and c[0]['element'][0]['param'] == COND, f'{rid} condition')
    tv = Schema(w._za(TR[:-4] + '.bfbs')).decode(out[TR])
    pos = {t['Name']: t['Position'] for g in tv['values'] for t in g['root']}
    require(all(abs(pos[KATY_SP][a] - b) < 1e-3 for a, b in zip('XYZ', KATY_XYZ)), 'Katy position')
    require(VIV[1] in pos, 'Vivillon transform')
    return {'katy': [KATY_XYZ, KATY_YAW], 'vivillon': [VIV[3], VIV[4]], 'members': len(out)}


def et_read(m):
    return (ET / 'romfs' / m).read_bytes()


def stage():
    out = merge(et_read)
    rep = checks(out)
    require(not STAGE.exists(), f'{STAGE} exists')
    doc = {'kind': 'xn-hour3-cortondo', 'native_verified': False, 'mounted': False,
           'base': 'EY production (W25_combined -> ET -> PG); built on retained chatgpt/ET/r1/effective/stock-production',
           'base_sha256': {m: hashlib.sha256(et_read(m)).hexdigest() for m in out},
           'mount': 'XN_hour3_cortondo.mount(data) after PG_progression.mount (merge on the mounted tables)',
           'event_script': 'none', 'report': rep, 'reference': {}}
    for rel, b in out.items():
        t = STAGE / 'reference/romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        with open(t, 'xb') as f:
            f.write(b)
        doc['reference'][rel] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    (STAGE / 'manifest.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return rep


def mount(data):
    from W9X_titan import private_write
    m = json.loads((ET / 'manifest.json').read_bytes())
    romfs = Path('\\\\?\\' + str(Path(data).resolve() / 'mods' / m['base_mod'] / 'romfs'))
    out = merge(lambda rel: (romfs / rel).read_bytes())
    checks(out)
    for rel, body in out.items():
        private_write(romfs / rel, body)
    return {'xn_hour3': STAGE.name, 'members': sorted(out)}


def hook():
    """Chain this layer after PG's mount (W25M_run.mount_like_ey hands W25_run.mount = PG_progression.mount)."""
    import PG_progression as pg
    lower = pg.mount

    def mount_then_xn(value, data, *a, **k):
        rep = lower(value, data, *a, **k)
        x = mount(data)
        return dict(rep, **x) if isinstance(rep, dict) else rep
    pg.mount = mount_then_xn


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(json.dumps(checks(merge(et_read))))
    elif a == ['--stage']:
        print(json.dumps(stage()))
    elif a[:1] in (['--dry-check'], ['--run']) and len(a) == 2:
        require((STAGE / 'manifest.json').is_file(), f'{STAGE.name} not staged')
        hook()
        import W25M_run
        sys.argv = [str(HERE / 'W25M_run.py')] + (['--check', a[1]] if a[0] == '--dry-check' else [a[1]])
        raise SystemExit(W25M_run.main())
    else:
        raise SystemExit(__doc__)
