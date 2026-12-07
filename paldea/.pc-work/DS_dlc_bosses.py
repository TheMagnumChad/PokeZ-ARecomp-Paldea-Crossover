"""Build standalone W9 DLC arena revisions from local inputs, entirely on D:."""

import argparse
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import json
import os
import re

import CL_raids as cl
import CV_raid_native as native
import W4_scene_write as scene
import W6C_build as w6
import W9_boss_build as boss
import W9_pattern as pattern
from CV_raids import FormContext, move_inputs
from DD_progress_flags import LAYER, STAGE as FLAGS, STORY, registered
from DI_form_slots import planned
from DS_dlc_source import catalogue
from W7_sv_registration import append_rows, rows
from W9_archive import Game, fnv
from W9_arena_bcfg import bousou_cfg_files, cfg_path
from W9_flat import guess
from W9_flat_write import encode_guess
from W9_paldea_set import raid_tags
from W20H_run import STAGE as MOVES


NAMES = {'stock': 'w9-ds03', 'compass': 'w9-dsc03', 'probe': 'w9-ds-oki03'}
CAPTURE = 'ProhibitCapture'


def move_stage(pin=None):
    from BI_items import ZA_MOVES
    if chosen := os.environ.get('DS_MOVES03B'):
        candidates = [Path(chosen).resolve(strict=True)]
    elif boss.SOURCE.game:
        candidates = sorted(MOVES.parent.glob(f'moves-03b-{boss.SOURCE.edition}-*'))
    else:
        candidates = [MOVES]
    with Game('sv', source=boss.SOURCE) as game:
        wanted = cl.digest(game.read_required(ZA_MOVES))
    matches = []
    for path in candidates:
        if not path.is_relative_to(cl.PRIVATE):
            raise ValueError('DS move stage must be private on D:')
        m, _, digest = cl.overlay(path)
        if (m['kind'] == 'w20-moves-03b' and m['source_sha256'] == wanted
                and m['source_edition'] == boss.SOURCE.edition and m['reference_only'] == (boss.SOURCE.game is None)
                and (pin is None or pin == digest)):
            matches.append(path)
    if len(matches) != 1:
        raise ValueError('Set DS_MOVES03B to the matching private moves-03b release for this SV copy')
    return matches[0]


def battle_entries(parties, ctx):
    tags = {t['tag']: t['tagJpn'] for g in boss.za_table('tag')[1]['values']
            for row in g['root'] for t in row['tags']}
    result = []
    for encounter in parties:
        for route in ('phases', 'strong'):
            team = encounter.get(route, [])
            for pos, p in enumerate(team):
                dev, form = p['sv_dev'], p['form']
                slot, za_form = ctx.forms.slots.get(f'{dev}-{form}', (ctx.w12_remap.get(str(dev), dev), form))
                terminal = pos == len(team) - 1
                key = f'ds{dev:04d}{"h" if route == "strong" else "n"}{pos + 1}'
                base_tags = [t for t in boss.titan_tags({'radius': 2.0}, first=False)
                             if t not in (boss.TAG['mega_pending'], boss.TAG['ally_endure'], boss.TAG['story'],
                                          'DontGiveCaptureExp', 'DontGiveExp')]
                base_tags += [boss.TAG['story'], tags[CAPTURE]]
                index = None
                if encounter.get('masks'):
                    index = (11, 10, 9, 5)[form]  # W22 form & 3 -> locked mask type
                elif encounter['key'] == 'terapagos' and form == 2:
                    index = 99
                if index is not None and index != 99:
                    base_tags = raid_tags({'tags': base_tags}, index, (50, True))
                else:
                    base_tags += [pattern.NEW_TAG_JPN, pattern.INTRO_DONE]
                    if index == 99:
                        base_tags += [pattern.SPARKLE_JPN, pattern.TYPE_TAG.format(t='Stellar')]
                p.update(boss='spn_pld_' + key, spawner='btl_spn_pld_' + key, encount='btl_ect_pld_' + key,
                         za_dev=slot, za_form=za_form, terminal=terminal)
                models = ctx.arena_models(slot, za_form)
                if not models:
                    raise ValueError(f'{key}: missing model catalogue entry')
                p['models'] = sorted(set(models.values()))
                row = {'id': key, 'devNo': slot, 'formNo': za_form, 'level': p['level'],
                       'sex': p['sex'] - 1,
                       'giant': encounter.get('giant', False), 'hp_strengthen': 160 + pos * 10,
                       'moves': [{'id': n, 'za_realtime': True} for n in p['moves']],
                       'tags': list(dict.fromkeys(base_tags))}
                result.append({**p, 'phase': row, 'transform': 'spn_pld_' + key + '_object', 'type_index': index or 0,
                               'battle_type': 'boss_pld_plain_nomsg' if index is None else f'boss_pld_tera_nomsg_{index:02d}'})
    if len({p['boss'] for p in result}) != len(result):
        raise ValueError('DS encounter keys collided')
    return result


@lru_cache(maxsize=8)
def pending_cfg(stem, dev):
    # Apply the exact W12_forms_03_worker.model host choice and za_portmon SUPPORT
    # rename. Mount rechecks these bytes against the eventual signed W12 plain cfg.
    import W12_port as port
    from CS_census import WORK

    forms = json.loads((WORK / 'census.json').read_bytes())['forms']
    heights = {r['height'] for key, r in forms.items() if int(key.split('-')[0]) == dev
               and any(m['stem'] == stem for m in r['models'])}
    height, = heights
    guest = Path(port.SV) / 'data' / stem[:6] / stem
    host = port.pick_host(str(guest), stem, height, dev)['folder']
    plain = cfg_path(int(host[2:6]), host[7:], False)
    return (Path(port.ROOT) / plain).read_bytes().replace(host.encode(), stem.encode())


def arena_cfgs(entries, ctx):
    pairs, pending = set(), {}
    for p in entries:
        for model in p['models']:
            m = re.fullmatch(r'pm(\d{4})/(pm\1_(\d{2}_\d{2}))/\2\.trmdl', model)
            if not m:
                raise ValueError(f'Invalid catalogue path: {model}')
            pair = int(m[1]), m[3]
            pairs.add(pair)
            if m[2] in ctx.forms.pending_models:
                pending[cfg_path(*pair, False)] = pending_cfg(m[2], p['sv_dev'])
    files, receipt = bousou_cfg_files(pairs, za_image=ctx.za_image,
                                      port_cfg=lambda name: pending.get(name) or ctx.read_w12(name))
    boss.check_arena_cfgs(files, {cfg_path(*pair, True) for pair in pairs}, receipt)
    return files, receipt, {k: cl.digest(v) for k, v in pending.items()}


def arena(parties, entries, base):
    from W9_paldea_set import BATTLE_TYPE

    _, members, base_sha = cl.overlay(base)
    # Import W9's Rogue patterns and presentation. Start the encounter tables from
    # stock so a standalone DS mount leaves the W4 field registry with its owner.
    files = {p: cl.checked(base / r['relative_file'], r) for p, r in members.items()
             if p.startswith(('param_ai/', 'ik_demo/', 'ik_effect/', 'world/ik_obj_template/')) or p == BATTLE_TYPE}
    raw = (boss.ZA / boss.BOSS_TABLE).read_bytes()
    stock = {boss.BOSS_TABLE: {'size': len(raw), 'sha256': cl.digest(raw), 'relative_file': boss.BOSS_TABLE}}
    files.update(native.battle_rows(entries, stock, boss.ZA))
    tree = guess(files[boss.BOSS_TABLE], depth=8)
    index = {r['s0']: r for r in tree['s0']['items']}
    intros = {r['s0'] for r in guess(files[BATTLE_TYPE], depth=8)['s0']['items']}
    for e in entries:
        row = index[e['boss']]
        row['s13'] = e['battle_type']
        if row['s13'] not in intros:
            raise ValueError(f'Unresolved boss intro: {row["s13"]}')
    for encounter in parties:
        for route in ('phases', 'strong'):
            phases = encounter.get(route, [])
            for first, second in zip(phases, phases[1:]):
                index[first['boss']]['s14'] = second['boss']
                index[second['boss']].update(s9='-1', s10='False')
    files[boss.BOSS_TABLE] = encode_guess(tree)
    if guess(files[boss.BOSS_TABLE], depth=8) != tree:
        raise ValueError('DS boss chain failed readback')
    return files, base_sha


def field(parties):
    import W7_sv_work as work

    groups = defaultdict(list)
    talks, results, placement, transforms, files, flags = [], [], [], [], {}, []
    donor_scene, donor = w6.spawner_donor()
    registration, names = registered(FLAGS / LAYER)
    work_manifest = json.loads((work.STAGE / 'manifest.json').read_bytes())
    work_table = (work.STAGE / work_manifest['layer_file']).read_bytes()
    if cl.digest(work_table) != work_manifest['overlay_sha256']:
        raise ValueError('W7 work table changed')
    work_names = set(rows(work_table)[1])
    for encounter in parties:
        dev = encounter['phases'][0]['sv_dev']
        npc, obj = f'npc_ds_{dev:04}', f'spawner_ds_{dev:013d}'
        won = f'CROSSOVER_DS_WON_{dev:04d}'
        flags.append(won)
        if 'strong' in encounter and 'sv_poststory_encounter' not in encounter:
            encounter['won_strong'] = won + '_STRONG'
            flags.append(encounter['won_strong'])
        source = encounter.get('interaction', encounter['site'])
        xyz = list(source['xyz'])
        if 'interaction' in encounter:
            xyz[0] += 2  # Leave the original entrance clear.
        node = w6.spawner_clone(donor, obj, xyz, npc, (0., 0., 0.))
        groups[source['area']].append(node)
        placement.append((npc, obj, 'attendant'))
        encounter.update(npc=npc, won=won, actor_xyz=xyz)
        unseen = {'name': 'flag_condition', 'op': 2, 'params': [won]}
        gates = [unseen]
        if 'release' in encounter:
            state = encounter['release']['StateWorkName']
            if state not in work_names:
                raise ValueError(f'Unregistered Snacksworth release work: {state}')
            gates += [{'name': 'work_condition', 'op': 1, 'params': [state, '1']}]
        branches = []
        for route in ('strong', 'phases'):
            if route not in encounter:
                continue
            team = encounter[route]
            eligible = list(gates)
            if 'strong' in encounter:
                eligible.append({'name': 'flag_condition', 'op': 1 if route == 'strong' else 2,
                                 'params': [STORY['paldea_clear']]})
            branches.append({'conds': [eligible], 'cmds': [[{'code': 39, 'params': [team[0]['boss'], cl.START]}]]})
            wins = [won]
            if route == 'strong' and 'won_strong' in encounter:
                wins.insert(0, encounter['won_strong'])
            results.append({'kind': 20, 'params': [team[-1]['boss']], 'branches': [
                {'conds': [[unseen]], 'cmds': [[{'code': 8, 'params': [f, 'TRUE']} for f in wins]]}]})
        talks.append({'kind': 1, 'params': [npc], 'branches': branches})
    if len(names) + len(flags) > 2048 or len(set(map(fnv, [*names, *flags]))) != len(names) + len(flags):
        raise ValueError('DS victory flags exceed capacity or collide')
    files[w6.L['flags']] = append_rows(registration, sorted(flags))
    files[work.MEMBER] = work_table
    files.update(w6.talk_tables(talks))
    files[cl.RESULT] = w6.T.append(w6._za(cl.RESULT), results)
    from W9_flat import Schema
    path = w6.L['placement']
    schema = Schema(w6._za(path + '.bfbs'))
    raw, _ = w6.build_placement(placement, {'attendant': 'npc_boy_m_00'})
    tree = schema.decode(raw)
    npcs = boss.find_rows(tree)
    for e in parties:
        condition, = npcs[e['npc']][1]['appearingConditionList']
        condition['element'] = [{'param': [{'condition': 'flag_condition', 'op': 2, 'param': [e['won']]}]}]
    files[path + '.bin'] = native.write_table(schema, tree, path)
    for area, nodes in groups.items():
        container = area + '_ds_boss'
        folder = f'{w6.SCN}/{area}/sub_scene'
        leaf = container + '_spn'
        links = [f'../{container}/{name}_/{name}.trscn' for name in (w6.HOLDER, leaf)]
        native.write_scene(files, f'{folder}/{container}_/{container}', container,
                           [scene.subscene(link) for link in links], links, 1)
        native.write_scene(files, f'{folder}/{container}/{w6.HOLDER}_/{w6.HOLDER}', w6.HOLDER, [], [], 1)
        native.write_scene(files, f'{folder}/{container}/{leaf}_/{leaf}', leaf, nodes, [], donor_scene['flag'])
        transforms.extend(w6.transform_rows([{'objects': nodes}]))
    base = w6._za(w6.L['transform'] + '.bin')
    path = w6.L['transform'] + '.bin'
    files[path], _ = w6.build_transform(transforms, base=base)
    w6.check_transform(base, files[path], transforms)
    return files, sorted(groups)


def check(files, encounters, entries):
    models = {}
    for key in ('spawner', 'encount'):
        schema, _, _ = boss.za_table(key)
        models[key] = boss.find_rows(schema.decode(files[boss.T[key] + '.bin'], enum_names=False))
    victories = {r['params'][0] for r in w6.T.rows(files[cl.RESULT]) if r['params']}
    bosses = {r['s0']: r for r in guess(files[boss.BOSS_TABLE], depth=8)['s0']['items']}
    for e in entries:
        spawner = models['spawner'][bosses[e['boss']]['s1']][1]['encountDataInfoList'][0]
        native_row = models['encount'][spawner['encountDataId']][1]
        assert (native_row['devNo'], native_row['formNo'], native_row['minLevel'], native_row['maxLevel']) == (
            e['za_dev'], e['za_form'], e['level'], e['level'])
        assert [m for m in native_row['wazaList'].values() if m] == e['moves']
        assert (e['boss'] in victories) == e['terminal']
        assert ('s14' not in bosses[e['boss']]) == e['terminal']
    talk = {r['params'][0]: r for r in w6.T.rows(files[w6.MAP_TRIGGER]) if r['kind'] == 1 and r['params']}
    for item in encounters:
        team = item['phases']
        keys = [br['cmds'][0][0]['params'][0] for br in talk[item['npc']]['branches']]
        assert keys[-1] == team[0]['boss'] and len(keys) == 1 + ('strong' in item)
        assert all(bosses[a['boss']]['s14'] == b['boss'] for a, b in zip(team, team[1:]))
        if item['key'] == 'terapagos':
            assert [p['form'] for p in team] == [0, 1, 2]
        if item.get('masks'):
            assert {p['form'] for p in team} == {0, 1, 2, 3}


def build(profile, probe=False):
    ctx = FormContext(planned(boss.SOURCE.identity()))
    active, move_sha = move_inputs(move_stage())
    parties, layer = catalogue(profile, active)
    if probe:
        parties = [p for p in parties if p['key'] == 'kitakami_okidogi']
    entries = battle_entries(parties, ctx)
    base = boss.STAGING / ('paldea-bosses-plain-c-cr02' if layer else 'paldea-bosses-plain-cr02') / 'overlay'
    files, base_sha = arena(parties, entries, base)
    cfg, cfg_rows, pending = arena_cfgs(entries, ctx)
    fields, areas = field(parties)
    files.update(cfg)
    files.update(fields)
    from DS_dlc_capture import add_symbols
    add_symbols(files, parties, ctx.forms)
    check(files, parties, entries)
    stage = NAMES['probe' if probe else profile]
    manifest = dict(kind='w9_boss_tables', mod=stage, native_load_verified=False,
        sv_identity=boss.SOURCE.identity(), profile=profile, encounters=parties, areas=areas,
        source_edition=boss.SOURCE.edition, fixture=boss.SOURCE.game is None, compass=layer,
        moves03b_sha256=move_sha, presentation_sha256=base_sha, bousou_cfg=cfg_rows,
        pending_plain_cfgs=pending, w12_03b=ctx.forms.receipt, w12_02=ctx.w12_manifest_sha256)
    manifest['files'] = [{'logical_path': path, 'relative_file': f'mods/{stage}/romfs/{path}',
                          'size': len(raw), 'sha256': cl.digest(raw)} for path, raw in sorted(files.items())]
    from W19_items import publish
    output = {'overlay/' + r['relative_file']: files[r['logical_path']] for r in manifest['files']}
    output['overlay/overlay-manifest.json'] = json.dumps(manifest, indent=1).encode()
    publish(output, boss.STAGING / stage)
    print(f'{stage}: {len(parties)} encounters, {len(entries)} arena phases, '
          f'{len(cfg_rows)} model cfgs, {len(manifest["files"])} verified files')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=NAMES)
    options = parser.parse_args()
    build('stock' if options.profile == 'probe' else options.profile, options.profile == 'probe')
