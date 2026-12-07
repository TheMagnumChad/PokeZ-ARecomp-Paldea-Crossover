"""Build the private Victory Road trainer layer from the selected SV edition and W6T stage."""
import argparse
import json
import math
import sys
from itertools import combinations

import BZ_transitions as bz
import CL_raids as cl
import CV_raids as cv
import W4_scene_write as scene
import W6C_build as B
import W6C_trigger as trigger
import W6T_trainers as w
from DD_progress_flags import BADGES, CHAMPION, LAYER, STAGE as DD_STAGE
from DG_mirror_writers import set_true
from DI_form_slots import planned
from W19_items import publish
from W7_sv_registration import append_rows, rows as flag_rows

ROOT = w.PRIVATE / ('chatgpt/FR/DK' if w.TF20 else 'chatgpt/DK')
RELEASE = 'w6t-league-01'
TALK_SUFFIX = '-tf1' if '--talk-fix' in sys.argv else w.TALK_SUFFIX
RELEASE += TALK_SUFFIX
STAGES = ROOT / 'release' / RELEASE
LABEL = 'dk-katy-cortondo-01'
# Source role, exterior door suffix, model class, TM move. Order follows first-clear levels.
GYMS = (
    ('mushi', 1, 'waitress', 884), ('kusa', 2, 'artist', 885),
    ('denki', 4, 'sch_young_f', 521), ('mizu', 3, 'chef', 886),
    ('normal', 5, 'businessman', 263), ('ghost', 7, 'sch_senior_f', 247),
    ('esper', 8, 'model', 94), ('koori', 6, 'sch_young_m', 861),
)
ELITE = (('jimen', 'ol'), ('hagane', 'sch_infant_f'), ('hikou', 'businessman'), ('dragon', 'dragontamer'))
ROLES = [(f'gym_{k}_leader_01', cls) for k, _, cls, _ in GYMS] + [
    (f'e4_{k}_01', cls) for k, cls in ELITE] + [('chairperson_01', 'ol'), ('rival_07', 'sch_girl')]


def selected_id(role, profile, option=1, rival='kusa'):
    if option not in (1, 2, 3) or rival not in ('kusa', 'hono', 'mizu'):
        raise ValueError('Invalid Compass option or Nemona team')
    return role + ('_' + rival if role == 'rival_07' else '') + (f'_opt{option}' if profile == 'compass' else '')


def role_ids(role):
    return w.ident('dk_' + role)


def placements():
    inventory = json.loads((w.PRIVATE / 'chatgpt/BZ/BZ_sv.json').read_bytes())
    doors = []
    for _, number, _, _ in GYMS:
        name = f'objects_un_gym_door01_{number:03}'
        row, = [r for r in inventory['transitions'] if r['name'] == name and r['frame'] == 'p1_wrld']
        back, = [r for r in inventory['transitions'] if
                 r['property_sheet'].get('mapChangeInfo', {}).get('destLocation') == name and r['frame'] == 'room']
        doors.append((row, back['property_sheet']['mapChangeInfo']['destOffset']))
    members = bz.resolve([r['scene'] for r, _ in doors])
    positions = []
    for r, offset in doors:
        raw = members[r['scene']][1]
        nodes = scene.parse(raw)['objects']
        chain = []
        for index in r['node_path']:
            node = nodes[index]
            transform = bz.srt(bz.reader(node['payload']).root, node['type'])
            if transform:
                chain.insert(0, transform)
            nodes = node['children']
        origin = bz.world_point(chain, (0, 0, 0))
        if math.dist(origin, r['source_xyz']) > .02:
            raise ValueError('Gym placement moved relative to BZ inventory')
        landing = bz.world_point(chain, tuple(offset[k] for k in 'xyz'))
        dx, dz = landing[0] - origin[0], landing[2] - origin[2]
        length = math.hypot(dx, dz)
        positions.append(([origin[0]+3*dx/length, landing[1], origin[2]+3*dz/length],
                          math.atan2(dx, dz), r['name']))
    def anchor(name):
        row, = [r for r in inventory['anchor_candidates'] if r['name'] == name and r['frame'] == 'p1_wrld']
        return row['xyz']
    x, y, z = anchor('mp_poke_league')
    rx, _, rz = anchor('mp_poke_league_rooftop')
    yaw = math.atan2(x-rx, z-rz)
    for i in range(6):
        side = (i-2.5)*4
        positions.append(([x+4*math.sin(yaw)+side*math.cos(yaw), y,
                           z+4*math.cos(yaw)-side*math.sin(yaw)], yaw, 'mp_poke_league'))
    return positions


def flag(name, on):
    return [{'name': 'flag_condition', 'op': 1 if on else 2, 'params': [name]}]


def admission(index, role, battle):
    won = role_ids(role)['flag']
    uncleared = [flag(won, False)]
    requirements = [()]
    if index < 8:
        own = f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{GYMS[index][0].upper()}'
        uncleared.append(flag(own, False))
        requirements = combinations([b for b in BADGES if b != own], index)
    else:
        previous = [role_ids(k)['flag'] for k, _ in ROLES[8:index]] if index >= 12 else []
        requirements = [(*BADGES, *previous)]
    return {'kind': 1, 'params': [role_ids(role)['npc']], 'branches': [
        {'conds': [*uncleared, *(flag(f, True) for f in group)],
         'cmds': [[{'code': 23, 'params': [battle]}]]} for group in requirements]}


def variant(row, role, cls, ctx, za, sv, active, items, common):
    key = row['trid']
    source = dict(row, trid='dk_' + key)
    converted, team, _ = w.project_trainer(source, za['donor'], ctx, 'singles', trainer_class=cls)
    converted['aiDouble'] = False
    ids = dict(role_ids(role), **{'trid': converted['trid'], 'btl': w.ident('dk_' + key)['btl']})
    move_names = {v:k for k,v in za['enums']['WazaID'].items()}
    item_names = {v:k for k,v in za['enums']['ItemID'].items()}
    for i, info in enumerate(team, 1):
        src, dst = row[f'poke{i}'], converted[f'poke{i}']
        moves = [sv['sv_enums']['WazaID'][src[f'waza{j}']['wazaId']] for j in range(1, 5)]
        for j, move in enumerate(moves, 1):
            dst[f'waza{j}']['wazaId'] = move_names.get(move, move)
        info.update(moves=moves, inactive_moves=[m for m in moves if m and m not in active],
                    gem_type=src.get('gemType'))
        if src['item'] != 'ITEMID_NONE':
            item = sv['sv_enums']['ItemID'][src['item']]
            target = items[item]['za_item'] if item in items else za['enums']['ItemID'][src['item']]
            dst['item'] = item_names.get(target, target)
            info.update(held_item=target)
            info.pop('item_dropped', None)
    return dict(common, ids=ids, sv_id=key, team=team, za_row=converted, change_gem=row.get('changeGem', False))


def base_overlay(profile):
    name = 'w6t-c-ds01-t1-f3' if profile == 'compass' else 'w6t-03-t1-f3'
    return w.PRIVATE / (name + ('-r2' if w.TF20 else '') + TALK_SUFFIX) / 'overlay'


def build(profile):
    if profile != w.PROFILE:
        raise ValueError('Load W6T with the requested profile')
    base_dir = base_overlay(profile)
    base_raw = (base_dir/'overlay-manifest.json').read_bytes()
    base = json.loads(base_raw)
    romfs = base_dir/'mods'/base['mod']/'romfs'
    def original(key):
        return cl.checked(romfs/key, base['files'][key])
    sv, za = w.read_sv(), w.read_za()
    if sv['edition'] != base['sv_source']['edition'] or sv['identity'] != base['sv_source']['identity']:
        raise ValueError('W6T and League SV sources differ')
    if sv['sha256'] != base['sv_source']['sha256'] or sv.get('compass') != base['sv_source'].get('compass'):
        raise ValueError('League source members or Compass delta differ from the W6T baseline')
    forms = planned(sv['identity'])
    if forms.receipt != base['w12_03b']:
        raise ValueError('W6T and League form maps differ')
    ctx = w.load_ctx(sv, za)
    admit, stock, _ = w.dlc_models()
    ctx.update(w12_admit=forms.apply(admit), za_catalog_forms=stock, w12_03b_models=forms.models, forms_only=True)
    items, active, deps = cv.inputs(cl.W19, cv.MOVES)
    item_map = json.loads((cl.W19/'W19_item_map.json').read_bytes())
    locs = placements()
    all_rows, actors, talks, results, records = [], [], [], [], []
    for i, (role, donor) in enumerate(ROLES):
        position, yaw, anchor = locs[i]
        cls = w.za_class(donor, None)
        common = dict(spawner=f'spawner_pld_dkl_{i:08}', court=f'bae_pld_dkl_{i:04}',
                      za_xyz=w.to_za(position, w.ground_y), za_rot=[0.,yaw,0.], tile=w.tile_of(position[0], position[2]),
                      model_id=w.pick_variant(role, za['families'][cls['family']]), **{'class': cls})
        keys = sorted({selected_id(role, profile, opt, starter) for opt in (1,2,3) for starter in ('kusa','mizu','hono')})
        variants = [variant(sv['trdata'][k], role, cls, ctx, za, sv, active, items, common) for k in keys]
        primary, = [v for v in variants if v['sv_id'] == selected_id(role, profile)]
        actors.append(primary)
        all_rows.extend(variants)
        talks.append(admission(i, role, primary['ids']['btl']))
        commands = [set_true(role_ids(role)['flag'])]
        reward = None
        if i < 8:
            kind, _, _, move = GYMS[i]
            tm, = [v for v in item_map.values() if v.get('sv_move') == move]
            operand = items[tm['sv_item']]['symbol'] or tm['dev_name']
            reward = dict(move=move, sv=tm['sv_item'], za=tm['za_item'], operand=operand,
                          new_operand=items[tm['sv_item']]['symbol'] is None)
            commands.extend([set_true(f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{kind.upper()}'),
                             {'code': 25, 'params': [operand,'1']}])
        if role == 'chairperson_01':
            commands.append(set_true(CHAMPION))
        for v in variants:
            results.append({'kind': 12, 'params':[v['ids']['btl']], 'branches':[
                {'conds':[flag(role_ids(role)['flag'], False)], 'cmds':[commands]}]})
        records.append(dict(role=role, anchor=anchor, position=common['za_xyz'], spawner=common['spawner'],
                            npc=role_ids(role)['npc'], court=common['court'], reward=reward, default=primary['sv_id'],
                            variants={v['sv_id']:dict(ids=v['ids'], team=v['team'], money_rate=v['za_row']['moneyRate'],
                                                     change_gem=v['change_gem']) for v in variants}))
    paths = B.L
    files = {}
    for field, writer, args in [('trdata',w.build_trdata,(all_rows,za)), ('btl',w.build_btl,(all_rows,))]:
        key = paths[field]
        files[key] = writer(original(key), *args)
    if TALK_SUFFIX in ('-tf4', '-tf6', '-tf7', '-tf20', '-tf21', '-tf22'):
        files.update(B.talk_tables(talks, {k: original(k) for k in (B.MAP_TRIGGER, B.NPC_TALK)}))
    else:
        key = paths['talk']
        talk_base = original(key)
        files[key] = trigger.append(talk_base, talks, before=trigger.wildcard_talk_index(talk_base))
    key = paths['result']
    result_base = original(key)
    first_phase = next(i for i,r in enumerate(trigger.rows(result_base)) if r['kind']==12 and r['params'] is None)
    files[key] = trigger.append(result_base, results, before=first_phase)
    members = [(e['ids']['npc'],e['spawner'],e['model_id']) for e in actors]
    asset, placement, transform = (paths[k]+'.bin' for k in ('asset','placement','transform'))
    files[asset], asset_ids = B.build_asset(members, base=original(asset))
    # W6H Fix 7: each League NPC carries its talk-started (primary) battle's trid and court.
    files[placement], _ = B.build_placement(members, asset_ids, base=original(placement),
                                            trainer_info=w.trainer_info(actors) if w.TF7 else None,
                                            battle_npcs={e['ids']['npc'] for e in actors} if w.TF20 else ())
    if w.TF22:                  # LF: league NPCs carry the primary SV trainer's personal name (extends the W6T bank)
        from LF_trainer_names import patch_imported
        patch_imported(files, {e['ids']['npc']: sv['trdata'][e['sv_id']].get('trNameLabel') for e in actors}, B.SV_SOURCE,
                       lambda key: original(key) if key in base['files'] else None)
    files[transform], _ = B.build_transform([(e['spawner'],e['za_xyz'],list(map(math.degrees,e['za_rot']))) for e in actors],
                                            base=original(transform))
    syskey = paths['flags']
    dd = (DD_STAGE/LAYER).read_bytes()
    _, dd_names = flag_rows(dd)
    _, old_names = flag_rows(original(syskey))
    # Preserve existing W6T save ordinals. Gate and writer operands look up DD names.
    files[syskey] = append_rows(original(syskey), [f for f in dd_names if f not in old_names])
    flags = flag_rows(files[syskey])[1]
    if not set((*BADGES,CHAMPION)).issubset(flags) or len(flags)>2048:
        raise ValueError('DD system flags incomplete or over capacity')
    files[w.ZA_EVENT_FLAG], _ = w.build_event_flags(actors,za,flags,original(w.ZA_EVENT_FLAG))
    scenes, _ = w.scene_files(actors, namespace='dkl')
    if scenes.keys() & base['files'].keys():
        raise ValueError('League scene collides with W6T')
    files.update(scenes)
    # W6T mounts the two original container spellings. Link the League sibling from both.
    container='p1_wrld_w6t_npc'
    link='../p1_wrld_dkl_npc_/p1_wrld_dkl_npc.trscn'
    for suffix in ('','_0'):
        key=f'{w.SCN}/p1_wrld/sub_scene/{container}_/{container}{suffix}.trscn'
        parent=scene.parse(original(key))
        parent['objects'].append(scene.subscene(link))
        parent['deps'].append(link)
        files[key]=scene.write(parent)
        assert scene.parse(files[key])==parent
    manifest = dict(stage=RELEASE,profile=profile,edition=sv['edition'],native_verified=False,
                    base_stage=base['stage'],base_mod=base['mod'],base_sha256=w.sha(base_raw), dependencies=deps,
                    dd_sha256=w.sha(dd), compass=sv.get('compass'), source_sha256=sv['sha256'], actors=records,
                    spawner_glue=B.SPAWNER_GLUE, files={k:{'bytes':len(v),'sha256':w.sha(v),
                    'before':base['files'].get(k,{}).get('sha256')} for k,v in files.items()})
    if w.TF6:
        # W6F: sorted TrainerData comes from w.build_trdata; the p1_wrld court container and its root link come
        # from the W6T -tf6 base (W6C -08 files, w.patch_root at mount).
        manifest['fix6'] = w.fix6_block(files, [w.AREA])
    return files, manifest


def stage(profile):
    files, m = build(profile)
    root=STAGES/profile
    root.parent.mkdir(parents=True,exist_ok=True)
    publish({'romfs/'+k:v for k,v in files.items()} | {'manifest.json':cl.json_bytes(m)},root)
    return m


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--compass',action='store_true')
    parser.add_argument('--stock',action='store_true')
    parser.add_argument('--talk-fix',action='store_true')
    parser.add_argument('--tf6',action='store_true')
    parser.add_argument('--tf7',action='store_true')
    parser.add_argument('--tf20',action='store_true')
    parser.add_argument('--tf21',action='store_true')
    parser.add_argument('--tf22',action='store_true')
    parser.add_argument('--doubles',choices=('skip','singles'))
    parser.add_argument('--w12',choices=('03b',))
    args=parser.parse_args()
    m=stage('compass' if args.compass else 'stock')
    print(m['profile'],len(m['actors']),'actors,',sum(len(r['variants']) for r in m['actors']),'teams')

