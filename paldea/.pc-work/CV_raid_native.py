"""Encode the current rotation as W6C field scenes and W9 arena rows."""

import os
import sys
from collections import defaultdict
from copy import deepcopy

import CL_raids as cl
import CV_raid_data as raid
import W4_scene_write as scene
import W6C_build as w6
import W9_boss_build as boss
from CH_services import world_roots
from W7_sv_registration import append_rows, rows
from W9_archive import fnv
from W9_flat import Schema, guess
from W9_flat_write import encode, encode_guess
from W9_paldea_set import raid_tags, shield_of
from W9_tera_stage import TYPES

# W6F (Fix 5): -tf6 raid stages stage each attendant area's empty court container and link it from the area root,
# the stock topology for an area that hosts battles. Raids add no TrainerData rows (Fix 6 does not apply).
TF6 = '--tf6' in sys.argv or os.environ.get('W6_TALK') == 'tf6'


def scene_name(area):
    return area + '_cv_raid'


def write_scene(files, stem, label, nodes, deps, flag):
    value = {'label': label, 'default': scene.DEFAULT, 'objects': nodes, 'deps': deps, 'flag': flag}
    raw = scene.write(value)
    if scene.parse(raw) != value:
        raise ValueError(f'CV scene failed round trip: {label}')
    for suffix in ('', '_0'):
        files[f'{stem}{suffix}.trscn'] = raw


def write_table(schema, value, path, *, enum_names=True):
    raw = encode(schema, value)
    if schema.decode(raw, enum_names=enum_names) != value:
        raise ValueError(f'CV table failed round trip: {path}')
    return raw


def root_links(area, files):
    try:
        w4, roots = world_roots(area)
    except FileNotFoundError:
        if area in ('p1_dk1b', 'p1_db2b'):
            return None
        raise
    container = scene_name(area)
    links = [f'../{area}/sub_scene/{container}_/{container}.trscn'] + ([w6.court_container_link(area)] if TF6 else [])
    for name, row in roots.items():
        value = scene.parse(cl.checked(w4 / name, row))
        for link in links:
            if link in value['deps']:
                raise ValueError('CV container already linked')
            value['objects'].append(scene.subscene(link))
            value['deps'].append(link)
        patched = scene.write(value)
        if scene.parse(patched) != value:
            raise ValueError('CV area root failed round trip')
        files[name] = patched
    return roots


def self_test_placement(files, base, count):
    leaves = []
    for path, raw in files.items():
        if path.endswith('_cv_raid_spn.trscn'):
            actors = [obj for obj in scene.parse(raw)['objects'] if w6.S.name(obj).startswith('spawner_cv_')]
            leaves.append({'objects': actors})
    transforms = w6.transform_rows(leaves)
    assert len(transforms) == count, 'CV scene attendant count changed'
    w6.check_transform(base, files[w6.L['transform'] + '.bin'], transforms)


def placement(active, presentations, transform_base):
    files, patched, arrivals, world = {}, {}, {}, {}
    donor_scene, donor = w6.spawner_donor()
    path = w6.L['placement']
    schema = Schema(w6._za(path + '.bfbs'))
    value = schema.decode(w6._za(path + '.bin'))
    donor_row = next(r for g in value['values'] for r in g['root'] if r['id'] == w6.PLACEMENT_DONOR)
    carrier, = (g['root'] for g in value['values'] if any(r['id'] == 'npc_driver_A01_r03_003' for r in g['root']))
    transforms = []
    groups = defaultdict(list)
    for entry in active:
        groups[entry['site']['area']].append(entry)
    for area, entries in groups.items():
        container = scene_name(area)
        holder, leaf = w6.HOLDER, container + '_spn'
        root = f'{w6.SCN}/{area}/sub_scene'
        links = [f'../{container}/{name}_/{name}.trscn' for name in (holder, leaf)]
        nodes = []
        for row in entries:
            site = row['site']
            x, y, z = site['xyz']
            xyz = raid.grounded(site['region'], (x + 1.3, y, z))
            npc = w6.spawner_clone(donor, row['spawner_object'], xyz, row['npc'], (0., 0., 0.))
            index = row['type_index']
            crystal = f'world/ik_obj_template/effect/battle/tera/tj{index:02d}_/tj{index:02d}_0.trsot'
            if crystal not in presentations:
                crystal = cl.CRYSTAL
            nodes.extend((npc, cl.crystal_object(donor, site, crystal=crystal, name=row['crystal'])))
            row_data = deepcopy(donor_row)
            row_data.update(id=row['npc'], assetId='npc_boy_m_00')
            cond, = row_data['appearingConditionList']
            info, = cond['spawnerObjectInfoList']
            info.update(objectName=row['spawner_object'], createScenePath=holder)
            carrier.append(row_data)
            transforms.extend(w6.transform_rows([{'objects': [npc]}]))
            arrivals[site['id']] = raid.grounded(site['region'], (xyz[0], xyz[1], xyz[2] + 1.0), lift=1.5)
        write_scene(files, f'{root}/{container}_/{container}', container,
                    [scene.subscene(link) for link in links], links, 1)
        write_scene(files, f'{root}/{container}/{holder}_/{holder}', holder, [], [], 1)
        write_scene(files, f'{root}/{container}/{leaf}_/{leaf}', leaf, nodes, [], donor_scene['flag'])
        if TF6:
            files.update(w6.court_container_files(area))
        world[area] = root_links(area, patched)
    files[path + '.bin'] = write_table(schema, value, path)
    files[w6.L['transform'] + '.bin'], _ = w6.build_transform(transforms, base=transform_base)
    self_test_placement(files, transform_base, len(active))
    return files, patched, world, arrivals


def battle_rows(active, presentations, presentation_root):
    files = {}
    for key, field, donor in (('encount', 'id', 'btl_ect_boss_0359_01'),
                              ('spawner', 'id', 'btl_spn_boss_0359_01'),
                              ('transform', 'Name', 'spn_boss_0359_01_object')):
        schema, value, _ = boss.za_table(key)
        path = boss.T[key] + '.bin'
        if path in presentations:
            member = presentations[path]
            value = schema.decode(cl.checked(presentation_root / member['relative_file'], member),
                                  enum_names=False)
        existing = boss.find_rows(value, field)
        group, template = existing[donor]
        for item in active:
            name = item[key]
            if name in existing:
                raise ValueError(f'CV arena ID collision: {name}')
            phase = item['phase']
            if key == 'encount':
                row = boss.za_encount(template, phase)
                row['itemDropInfoList'] = None
                if 'sex' in phase:
                    row['sex'] = phase['sex']
            elif key == 'spawner':
                row = boss.za_spawner(template, phase, 'ba_area_0359_01')
            else:
                row = dict(template, Name=name)
            if row[field] != name:
                raise ValueError(f'CV arena row ID mismatch: {name}')
            group['root'].append(row)
        files[path] = write_table(schema, value, path, enum_names=False)

    path = boss.BOSS_TABLE
    base = presentations[path]
    value = guess(cl.checked(presentation_root / base['relative_file'], base), depth=8)
    existing = {row['s0'] for row in value['s0']['items']}
    for item in active:
        if item['boss'] in existing:
            raise ValueError(f'CV boss ID collision: {item["boss"]}')
        value['s0']['items'].append({'s0': item['boss'], 's1': item['spawner'],
                                     's7': 'ba_battle_area_0359_01',
                                     's13': f'boss_pld_tera_nomsg_{item["type_index"]:02d}'})
    value['s0']['_vector_of_tables'] = len(value['s0']['items'])
    files[path] = encode_guess(value)
    if guess(files[path], depth=8) != value:
        raise ValueError('CV boss table failed round trip')
    return files


def triggers(active, *, mirror_writers=False, result_base=None, sidecar=False):
    path = w6.L['flags']
    stock = w6._za(path)
    _, names = rows(stock)
    flags = [row['won'] for row in active]
    if mirror_writers and any(not flag.startswith('CROSSOVER_CV_') for flag in flags):
        raise ValueError('CV boss victory requires a raid-local won flag')
    hashes = [fnv(name) for name in names + ([] if sidecar else flags)]
    if len(hashes) > 2048 or len(hashes) != len(set(hashes)):
        raise ValueError('CV flag capacity or hash collision')
    files = {} if sidecar else {path: append_rows(stock, flags)}
    if not sidecar and rows(files[path])[1] != names + flags:
        raise ValueError('CV flags failed round trip')
    talks, results = [], []
    for row in active:
        gate = {'name': 'flag_condition', 'op': 2, 'params': [row['won']]}
        talks.append({'kind': 1, 'params': [row['npc']], 'branches': [
            {'conds': [[gate]], 'cmds': [[{'code': 39, 'params': [row['boss'], cl.START]}]]}]})
        grants = [{'code': 25, 'params': [sym, str(amount)]} for sym, amount in row['payout']]
        results.append({'kind': 20, 'params': [row['boss']], 'branches': [
            {'conds': [[gate]], 'cmds': [[*grants, {'code': 8, 'params': [row['won'], 'TRUE']}]]}]})
    files.update(w6.talk_tables(talks))
    stock = result_base if result_base is not None else w6._za(cl.RESULT)
    keys = {(r['kind'], tuple(r['params'] or ())) for r in w6.T.rows(stock)}
    if any((r['kind'], tuple(r['params'])) in keys for r in results):
        raise ValueError('CV result trigger key collision')
    files[cl.RESULT] = w6.T.append(stock, results)
    return files


def build_layer(data, lineup, cfg_files, presentation_root, ctx, *, replay=False, mirror_writers=False, sidecar=False):
    from CV_raids import MOD, admissible, payout

    presentation, dependencies, sha = cl.overlay(presentation_root)
    style = cl.overlay(cl.W9)[0]['tags']
    sites = {s['id']: s for s in data['sites']}
    active, skipped = [], []
    for index, choice in enumerate(lineup, 1):
        site = sites[choice['site']]
        row = data['encounters'][choice['encounter']]
        gem = choice['tera_type']
        if not admissible(row) or gem not in TYPES:
            skipped.append(choice)
            continue
        key = f'cv{index:04d}'
        tera_index = TYPES.index(gem)
        tags = raid_tags({'tags': [tag for tag in style if 'Tera' not in tag and 'テラ' not in tag
                                  and tag not in {boss.TAG['ally_endure'], boss.TAG['repeat'],
                                                  boss.TAG['mega_pending']}]},
                         tera_index, shield_of({'bossDesc': row['desc']}))
        sp = row['species']
        phase = {'id': key, 'devNo': sp['arena_devNo'], 'formNo': sp.get('arena_formNo', sp['formNo']),
                 'level': row['level'], 'hp_strengthen': row['hp_strengthen'],
                 'moves': [{'id': n, 'za_realtime': True} for n in row['moves']],
                 'tags': list(dict.fromkeys(tags))}
        if 'arena_sex' in sp:
            phase['sex'] = sp['arena_sex']
        if replay and not set(row['moves']) <= ctx.za_waza:
            raise ValueError('CV replay requires stock real-time move params')
        active.append({'site': site, 'type_index': tera_index, 'phase': phase, 'cfg_paths': row['cfg_paths'],
                       'encount': 'btl_ect_pld_' + key, 'spawner': 'btl_spn_pld_' + key,
                       'transform': 'spn_pld_' + key + '_object', 'boss': 'spn_pld_' + key,
                       'npc': 'npc_' + key, 'spawner_object': f'spawner_cv_{index:013d}',
                       'crystal': f'crystal_cv_{index:013d}',
                       'won': 'CROSSOVER_CV_' + cl.digest(cl.json_bytes([choice, data.get('day')]))[:16].upper(),
                       'payout': payout(data, row, site['id'] + choice['encounter'])})
    if replay and len(active) != 1:
        raise ValueError('A CV replay must admit exactly one arena row')
    transform_base = w6.trainer_transform_base() if data['fixture'] else w6._za(w6.L['transform'] + '.bin')
    files, patched, world, arrivals = placement(active, dependencies, transform_base)
    files.update(battle_rows(active, dependencies, presentation_root))
    result_base = None
    if mirror_writers and cl.RESULT in dependencies:
        w7_sha = presentation.get('w7_flag_table_sha256')
        if w7_sha and w7_sha != data['w7_flag_table_sha256']:
            raise ValueError('CV and its W9 result base require the same W7 flag table')
        member = dependencies[cl.RESULT]
        result_base = cl.checked(presentation_root / member['relative_file'], member)
    files.update(triggers(active, mirror_writers=mirror_writers, result_base=result_base, sidecar=sidecar))
    wanted_cfgs = {p for entry in active for p in entry['cfg_paths']} if replay else set(cfg_files)
    forms = {}
    if hasattr(ctx, 'forms'):
        from W9_arena_bcfg import cfg_path

        pending = {(int(stem[2:6]), stem[7:]) for stem in ctx.forms.pending_models}
        used = {p for entry in active for p in entry['cfg_paths']}
        forms['pending_form_cfgs'] = sorted(pair for pair in pending if cfg_path(*pair, True) in used)
    files.update({p: cfg_files[p] for p in wanted_cfgs if p in cfg_files})
    for path, member in dependencies.items():
        if path not in files:
            files[path] = cl.checked(presentation_root / member['relative_file'], member)
    out = {f'mods/{MOD}/romfs/{p}': raw for p, raw in files.items()}
    if sidecar:
        aliases = sorted(row['won'] for row in active)
        if len(set(aliases)) != len(aliases):
            raise ValueError('Duplicate raid state identity')
        # A dated choice already has its own stable alias in the legacy triggers.
        out['cv-sidecar.json'] = cl.json_bytes({
            'schema': 'CV_V1', 'day': data['day'], 'aliases': aliases,
            'rotation': lineup, 'bits_per_alias': 2,
            'clear_bit': 0, 'reward_bit': 1})
    out.update(patched)
    return out, {'staged': len(active), 'excluded': skipped,
                 'placement_layout': 'w6c-proof-03',
                 'transform_base': w6.TRAINER_STAGE if data['fixture'] else 'stock',
                 'world_roots': {area: roots for area, roots in world.items() if roots},
                 'pending_world_roots': [area for area, roots in world.items() if not roots],
                 'w9_manifest': sha, 'w12_manifest': ctx.w12_manifest_sha256,
                 'arrival': next(iter(arrivals.values())) if replay else None, **forms,
                 **({'fix6': {'battle_containers': {area: w6.court_container_link(area) for area in world},
                              'trdata': 'not staged (raids add no TrainerData rows)',
                              'talk_tables': [w6.MAP_TRIGGER, w6.NPC_TALK]}} if TF6 else {})}
