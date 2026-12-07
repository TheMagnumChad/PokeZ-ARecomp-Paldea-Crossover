"""Materialize a single ordinary field capture after each terminal arena victory."""

from collections import defaultdict
from copy import deepcopy

import W5R_build as wild
from W5D_build_spawns import DONOR_NAME, STOCK_ZONE, ZoneScenes, f32, object_name
from W9_flat_write import encode


CARRIERS = {'p1_dk1v': 'dsk1', 'p1_db2v': 'dsb2', 'p1_wrlv': 'dsp0', 'p1_az0b': 'dsaz'}


def flag(name, enabled=True):
    return [{'element': [{'param': [{'condition': 'flag_condition', 'op': 1 if enabled else 2, 'param': [name]}]}]}]


def add_symbols(files, encounters, forms):
    from W9_boss_build import find_rows

    by_area = defaultdict(list)
    for item in encounters:
        point = item.get('interaction', item['site'])
        by_area[point['area']].append(item)
    adds = {key: [] for key in wild.TABLE_PATHS}
    tables = {}
    fields = dict(encount='id', spawner='id', transform='Name', fwz='zoneID', wzd='zoneId')
    donors = dict(encount=wild.CONTROL_ENCOUNTER, spawner='id_' + DONOR_NAME,
                  transform=DONOR_NAME, fwz='a0102_w01', wzd='a0102_w01')
    for key, path in wild.TABLE_PATHS.items():
        schema, stock, _ = wild.table(key)
        tree = schema.decode(files[path + '.bin'], enum_names=False) if path + '.bin' in files else stock
        donor, = [r for r in wild.rows_of(stock) if r[fields[key]] == donors[key]]
        tables[key] = schema, tree, donor
    for area, items in by_area.items():
        carrier = CARRIERS[area]
        zone = f'{area}_wild_{carrier}'
        assert len(zone) == len(STOCK_ZONE)
        names = dict(area=area, zone=zone, carrier=carrier, leaf=zone + '_pokemon_spawner',
                     base=f'world/ik_scene/field/area/{area}/sub_scene/{area}_zone')
        builder = ZoneScenes(None, scene_names=names)
        for key, (body, _, _, _) in builder.zone_tables().items():
            role, = [k for k in ('fwz', 'wzd') if key == wild.TABLE_PATHS[k] + '.bin']
            schema = tables[role][0]
            row, = [r for r in wild.rows_of(schema.decode(body, enum_names=False)) if r[fields[role]] == carrier]
            adds[role].append(row)
        points = []
        for item in items:
            dev = item['phases'][0]['sv_dev']
            obj = object_name('ds', dev)
            # The field symbol uses the former battle attendant's position. The
            # attendant's appearing condition becomes false after the same victory.
            xyz = list(map(f32, item['actor_xyz']))
            points.append((obj, xyz))
            spawn = deepcopy(tables['spawner'][2])
            spawn.update(id='id_' + obj, activationCondition=flag(item['won']), activationConditionForUi=None)
            appearance, = spawn['appearanceSpawnerObjectInfoList']
            appearance.update(objectName=obj, createScenePath=zone + '_pokemon_object')
            appearance['zoneInfo']['zoneId'] = carrier
            tf = deepcopy(tables['transform'][2])
            tf.update(Name=obj, Position=dict(zip('XYZ', xyz)))
            adds['transform'].append(tf)
            drop, = spawn['encountDataInfoList']
            spawn['encountDataInfoList'] = []
            captures = [('standard', item.get('sv_poststory_encounter', item['phases'][-1]))]
            if 'strong' in item and 'sv_poststory_encounter' not in item:
                captures.append(('strong', item['strong'][-1]))
            item['capture'] = []
            for route, p in captures:
                form = 0 if item['key'] == 'terapagos' else p['form']
                slot, za_form = forms.slots.get(f'{dev}-{form}', (item['phases'][0]['za_dev'], form))
                if f'{slot:04d}_{za_form:02d}_00' not in forms.wild_stems:
                    raise ValueError(f'No W16 field behavior for capture {slot}/{za_form}')
                encounter_id = f'ect_ds_get_{dev}_{route}'
                row = deepcopy(tables['encount'][2])
                row.update(id=encounter_id, devNo=slot, formNo=za_form, sex=p['sex'] - 1,
                           minLevel=p['level'], maxLevel=p['level'], oyabunProbability=0.,
                           oyabunAdditionalLevel=0, itemDropInfoList=None, holdItem=None,
                           wazaList=dict(zip(('waza1', 'waza2', 'waza3', 'waza4'), (p['moves'] + [0] * 4)[:4])))
                adds['encount'].append(row)
                link = deepcopy(drop)
                link.update(encountDataId=encounter_id, tagList=None, activationConditionForUi=None,
                            activationCondition=(flag(item['won_strong'], route == 'strong') if len(captures) == 2
                                                 else wild.FORCE),
                            repopProbability={'afterCaptured': 0, 'afterDefeated': 100})
                spawn['encountDataInfoList'].append(link)
                item['capture'].append(dict(source=p['label'], level=p['level'], za_dev=slot, za_form=za_form,
                                            encount=encounter_id, spawner=spawn['id'], route=route))
            adds['spawner'].append(spawn)
        files.update(builder.files({'ds': points}, smoke=True))
    for key, additions in adds.items():
        schema, tree, _ = tables[key]
        wild.append_rows(tree, additions, fields[key], donors[key])
        # W5R compares every stock row; all captured rows here have been cloned
        # from decoded donors so defaults and optional fields round-trip exactly.
        raw = encode(schema, tree)
        if schema.decode(raw, enum_names=False) != tree:
            raise ValueError(f'DS capture table failed readback: {key}')
        files[wild.TABLE_PATHS[key] + '.bin'] = raw
    for item in encounters:
        for catch in item['capture']:
            spn = find_rows(tables['spawner'][1])[catch['spawner']][1]
            assert spn['activationCondition'] == flag(item['won'])
            link, = [e for e in spn['encountDataInfoList'] if e['encountDataId'] == catch['encount']]
            assert link['repopProbability'] == {'afterCaptured': 0, 'afterDefeated': 100}
