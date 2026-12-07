"""KZ: embed the Tera Type change chef (SV tr0430_chef) and its A-button point into the Treasure Eatery room p1_dmed.

Static only (reads the D: private stages, writes a new private release; no game, lock or build).

    KZ_embed.py build [stock|compass]   -> D:/Games/Paldea/pc-agent-20261114/private/chatgpt/KZ/release/<DW release>-kz01/<profile>
    KZ_embed.py check [stock|compass]   -> re-reads the release: hashes, tables, scenes, trigger rows
    KZ_embed.py sv    [stock|compass]   -> W24 -sv overlay (v2 pack, template 4097) over the kz01 release
    KZ_embed.py self-test

The release is the DW (w6t-league-02<TFX>) release plus, in p1_dmed only:
  * the chef spawner (`spawner_pld_kpc_00000000`) appended to DW's own p1_dmed_..._dkl_room leaf, at SV's room-local
    position and yaw (-3.17, 0, -25.69, 90 deg),
  * the placement row `npc_pld_kpc_chef` (stand-in asset: the stock donor model; the -sv step swaps in W24 template
    4097 = tr0430_chef-tr0430_00), the transform row, a kind-1 talk row + npc_talk_data row,
  * the invisible A-button point `kp_chef_talk` (HM pos_object, 3 x 3 x 1.5 box 1.3 m in front of the chef) appended
    to DW's p1_dmed ce_doors leaf, and its kind-4 trigger row,
in both trigger tables (the QA-open map trigger and production-trigger.bin).
Nothing DW, DK, W25 or W25R built is edited: every other file is copied byte for byte (sha-checked) and W25R's
Medali test places no event in the room (its waiter and the order are the field QA stand-ins).
"""
import copy
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ.setdefault('W6_TALK', 'tf7')

import DW_league as dw  # noqa: E402
import DU_interiors as du  # noqa: E402
import KP_chef as K  # noqa: E402
import KP_stage as KS  # noqa: E402
import W6C_build as B  # noqa: E402
import W6C_scene as S  # noqa: E402
import W4_scene_write as W  # noqa: E402
from DK_league import cl, scene, w  # noqa: E402
from W19_items import publish  # noqa: E402

ce = du.ce
ROOM = K.CHEF['room']                                   # p1_dmed
NPC = 'npc_pld_kpc_chef'
SPAWNER = 'spawner_pld_kpc_00000000'
POINT = KS.POINT                                        # kp_chef_talk
XYZ = list(K.CHEF['pos'])
YAW = K.CHEF['yaw']
SV_FOLDER = 'tr0430_chef'
SV_KEY = 'tr0430_chef-tr0430_00'
KZ = K.PRIVATE / 'chatgpt/KZ/release'
RELEASE = dw.RELEASE + '-kz01'
OUT = KZ / RELEASE
HOST = 'PokemonCenterEvent'
MSG_BANK = K.BANK
GREETING = 'msg_w25_sub_011_takara_cook_00'             # KP bank key of cook_00 (see KP_stage.bank)
LEAF_MARK = f'/{ROOM}/sub_scene/{ROOM}_dkl_npc/{ROOM}_placement_npc_spawner_dkl_room_/'
DOORS = ce.leaf_path(ROOM)


def talk_branches():
    flag = {'name': 'flag_condition', 'op': 1, 'params': [KS.GATE_FLAG]}
    return [{'conds': [[flag]], 'cmds': [[{'code': 22, 'params': [HOST, K.EVENT_KEY]}]]},
            {'conds': [[B.FORCE if hasattr(B, 'FORCE') else {'name': 'force_condition', 'op': None, 'params': None}]],
             'cmds': [[{'code': 3, 'params': [NPC, MSG_BANK, GREETING, '1']}]]}]


def rows():
    br = talk_branches()
    return ({'kind': 1, 'params': [NPC], 'branches': br}, {'kind': 4, 'params': [POINT], 'branches': copy.deepcopy(br)})


def load_base(profile):
    root = dw.STAGES / profile
    m = json.loads((root / 'manifest.json').read_bytes())
    files = {}
    for rel, row in m['files'].items():
        raw = (root / 'romfs' / rel).read_bytes()
        if w.sha(raw) != row['sha256']:
            raise ValueError(f'DW release changed: {rel}')
        files[rel] = raw
    extra = {}
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and rel != 'manifest.json' and not rel.startswith('romfs/'):
            extra[rel] = p.read_bytes()
    return root, m, files, extra


def spawner_leaves(files):
    keys = sorted(k for k in files if LEAF_MARK in k and k.endswith('.trscn'))
    if len(keys) != 2:
        raise ValueError(f'Expected the two spellings of the p1_dmed dkl_room leaf, found {keys}')
    return keys


def put_both(files, keys, body):
    for k in keys:
        files[k] = body


def add_spawner(files):
    keys = spawner_leaves(files)
    leaf = scene.parse(files[keys[0]])
    if any(S.name(o) == SPAWNER for o in leaf['objects']):
        raise ValueError('chef spawner already in the leaf')
    o = copy.deepcopy(leaf['objects'][0])
    S.rename(o, S.name(o), SPAWNER)
    S.set_pose(o, translation=XYZ, rotation=[0., YAW, 0.])
    for i, x in enumerate([o] + B._walk(o)):
        if x['id'] is not None:
            x['id'] = W.object_id('kpc', SPAWNER, i)
    B.check_spawner(o, SPAWNER)
    leaf['objects'].append(o)
    body = W.write(leaf)
    if W.parse(body) != leaf:
        raise ValueError('spawner leaf did not read back')
    put_both(files, keys, body)
    return keys


def add_point(files):
    import HM_shops2 as hm
    donor, display = hm.pos_donors()
    xyz, yaw = KS.point_pose()
    obj = hm.pos_object(donor, display, POINT, xyz, yaw, KS.POINT_BOX)
    keys = [DOORS, DOORS.removesuffix('.trscn') + '_0.trscn']
    leaf = scene.parse(files[keys[0]])
    if any(ce.objects.name(o) == POINT for o in leaf['objects']):
        raise ValueError('chef point already in the doors leaf')
    leaf['objects'].append(obj)
    put_both(files, keys, ce.encode_scene(leaf))
    return keys, xyz, yaw


def tables(files, trigger_extra):
    from W6C_trigger import append as trig_append
    import W6C_trigger as T
    asset_k, place_k, trans_k = (B.L[k] + '.bin' for k in ('asset', 'placement', 'transform'))
    import W24_sv_overlay as O
    donor, = [r for r in O._schema(O.ASSET).decode(files[asset_k])['root'] if r['assetId'] == B.ASSET_DONOR]
    model = donor['npcInfoList'][0]['objectTemplateId']
    members = [(NPC, SPAWNER, model)]
    new_asset, asset_ids = B.build_asset(members, base=files[asset_k])
    new_place, _ = B.build_placement(members, asset_ids, base=files[place_k], trainer_info={})
    rows_t = [(SPAWNER, XYZ, [0., math.degrees(YAW), 0.])]
    new_trans, _ = B.build_transform(rows_t, base=files[trans_k])
    B.check_transform(files[trans_k], new_trans, rows_t)
    talk, point = rows()
    tt = B.talk_tables([talk], base={B.MAP_TRIGGER: files[B.MAP_TRIGGER], B.NPC_TALK: files[B.NPC_TALK]})
    out = {asset_k: new_asset, place_k: new_place, trans_k: new_trans, B.NPC_TALK: tt[B.NPC_TALK],
           B.MAP_TRIGGER: trig_append(tt[B.MAP_TRIGGER], [point])}
    return out, dict(stand_in_model=model, asset=asset_ids[model], keys=[B.MAP_TRIGGER, B.NPC_TALK, asset_k, place_k, trans_k])


def production(raw):
    from W6C_trigger import append as trig_append
    talk, point = rows()
    return trig_append(B.build_map_talk([talk], base=raw), [point])


def build(profile='stock'):
    root, m, files, extra = load_base(profile)
    before = {k: w.sha(v) for k, v in files.items()}
    spawn_keys = add_spawner(files)
    point_keys, pxyz, pyaw = add_point(files)
    new_tables, tinfo = tables(files, None)
    files.update(new_tables)
    prod = production(extra['production-trigger.bin'])
    if w.sha(extra['production-trigger.bin']) != m['production_trigger']:
        raise ValueError('production trigger differs from the DW manifest')
    kp = json.loads((K.ROOT / 'manifest.json').read_bytes())
    m2 = dict(m)
    m2.update(stage=RELEASE, parent_stage=dw.RELEASE, parent_sha256_manifest=w.sha((root / 'manifest.json').read_bytes()),
              production_trigger=w.sha(prod), kz=dict(
                  npc=NPC, spawner=SPAWNER, room=ROOM, sv_scene=K.CHEF['scene'], xyz=XYZ, yaw_rad=YAW, point=POINT,
                  point_xyz=pxyz, point_yaw_rad=pyaw, gate_flag=KS.GATE_FLAG, host_key=K.EVENT_KEY, bank=MSG_BANK,
                  w24=dict(key=SV_KEY, folder=SV_FOLDER, template=4097, converter='w24-convert2-03 (v2); sv step: KZ_embed.py sv'),
                  tables=tinfo, spawner_leaf=spawn_keys, doors_leaf=point_keys, kp_manifest_sha256=w.sha(json.dumps(kp, sort_keys=True).encode()),
                  needs=['KP data layer r1 (kp_tera text bank), host kp-tera (mh-30) for the flag-on branch']))
    changed = {k for k in files if before.get(k) != w.sha(files[k])}
    m2['files'] = {k: dict(bytes=len(v), sha256=w.sha(v), before=m['files'].get(k, {}).get('before')) for k, v in files.items()}
    m2['kz']['changed'] = sorted(changed)
    out = {f'romfs/{k}': v for k, v in files.items()}
    out.update({k: v for k, v in extra.items() if k != 'production-trigger.bin'})
    out['production-trigger.bin'] = prod
    out['manifest.json'] = cl.json_bytes(m2)
    dest = OUT / profile
    dest.parent.mkdir(parents=True, exist_ok=True)
    publish(out, dest)
    print(profile, RELEASE, len(files), 'members', len(changed), 'changed')
    return dest


def check(profile='stock'):
    dest = OUT / profile
    m = json.loads((dest / 'manifest.json').read_bytes())
    root, bm, base_files, extra = load_base(profile)
    for rel, row in m['files'].items():
        if w.sha((dest / 'romfs' / rel).read_bytes()) != row['sha256']:
            raise ValueError(f'hash mismatch {rel}')
    changed = set(m['kz']['changed'])
    for rel in set(m['files']) | set(base_files):
        same = rel in base_files and rel in m['files'] and m['files'][rel]['sha256'] == bm['files'][rel]['sha256']
        if same == (rel in changed):
            raise ValueError(f'change record wrong for {rel}')
    import W24_sv_overlay as O
    files = {k: (dest / 'romfs' / k).read_bytes() for k in m['files']}
    place = O._schema(O.PLACEMENT).decode(files[B.L['placement'] + '.bin'])
    mine = [r for g in place['values'] for r in g['root'] if r['id'] == NPC]
    base_place = O._schema(O.PLACEMENT).decode(base_files[B.L['placement'] + '.bin'])
    n0 = sum(len(g['root']) for g in base_place['values'])
    assert len(mine) == 1 and sum(len(g['root']) for g in place['values']) == n0 + 1
    info = mine[0]['appearingConditionList'][0]['spawnerObjectInfoList'][0]
    assert info['objectName'] == SPAWNER, info
    leaf = scene.parse(files[spawner_leaves(files)[0]])
    assert [S.name(o) for o in leaf['objects']].count(SPAWNER) == 1
    pose = S.pose([o for o in leaf['objects'] if S.name(o) == SPAWNER][0])
    assert [round(v, 3) for v in pose[2]] == [round(v, 3) for v in XYZ], pose
    doors = scene.parse(files[DOORS])
    assert sum(1 for o in doors['objects'] if ce.objects.name(o) == POINT) == 1
    import W6C_trigger as T
    for table in (files[B.MAP_TRIGGER], (dest / 'production-trigger.bin').read_bytes()):
        rs = T.rows(table)
        assert [r['params'] for r in rs if r['kind'] == 1 and r['params'] == [NPC]] == [[NPC]]
        assert [r['params'] for r in rs if r['kind'] == 4 and r['params'] == [POINT]] == [[POINT]]
    print('check ok', profile, len(m['files']), 'files', len(changed), 'changed')


def sv(profile='stock'):
    import W24_sv_overlay as O
    original = O.map_dk

    def with_chef(stage_dir):
        out = original(stage_dir)
        out[NPC] = SV_FOLDER
        return out
    O.map_dk = with_chef
    w6t = O.map_w6t
    O.map_w6t = lambda stage_dir, edition='violet': w6t(stage_dir, edition)     # map_dk calls it without the edition
    O.SV_IDS.pop(NPC, None)
    v = O.build('dk', OUT / profile, name=f'{RELEASE}-{profile}-sv', rev='v2')
    print('sv', v['stage'], len(v['npcs']), 'npcs', v['unconverted'], v['npcs'].get(NPC), v['templates'].get(SV_KEY))
    return v


def self_test():
    talk, point = rows()
    assert talk['branches'][0]['cmds'][0][0]['params'] == [HOST, 'KP_TERA_CHEF']
    assert point['kind'] == 4 and point['params'] == [POINT]
    assert LEAF_MARK in f'x{LEAF_MARK}y'
    return 'ok'


if __name__ == '__main__':
    mode, *rest = sys.argv[1:] or ['self-test']
    prof = rest[0] if rest else 'stock'
    if mode == 'build':
        build(prof)
    elif mode == 'check':
        check(prof)
    elif mode == 'sv':
        sv(prof)
    else:
        print('KZ self-test', self_test())
