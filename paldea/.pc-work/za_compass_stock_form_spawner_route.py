"""Trace one exact stock Scatterbug form-6 encounter to its original spawner and transform."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_za_wild_spawn_tables import (Archive, IMAGE, OWNER, SPAN, TABLES, Schema, _Budget, fnv, ids, number,
                                         object_fields, object_type, reflected_member, source_stamp, text)
from violet_scene_enrollment_attribution import require
from za_native_hotel_saved_pose_compare import released_report
from za_native_wild_roster_trace import ROSTER_JOB, ROSTER_REPORT_SHA
from za_poco_spawner_force_condition import stored_text
from za_poco_spawner_row import members_of, spawner_key
from za_poco_stock_spawner_holder import HOLDER, STOCK_OBJECT, TOKEN
from za_poco_stock_spawner_holder_edge import JOB as HOLDER_JOB, OWNER as HOLDER_OWNER, OWNER_EXTENT, REPORT_SHA as HOLDER_SHA


ANALOGUE_JOB = 'paldea-za-compass-stock-form-parameter-analogue-01'
ANALOGUE_SHA = '198a04973dedd02d7bb41a01226dd6ed5bd7876f194f021b2ba53a0c532bbe4d'
EDGE_JOB = 'paldea-za-poco-stock-spawner-holder-edge-01'
EDGE_SHA = '2b86aa2fa323708f77bb1a0e10befba85d31a6cfd43b66a07d501206c38f550d'
ROSTER_ICON = 'arc/ik_pokemondatapm0706pm0706_00_00iconpm0706_00_00_00_0.bntx.trpak'
COUNTS = {'encounter': 1_966, 'spawner': 2_211, 'transform': 2_108}
TARGET, CONTROL = (664, 6), (661, 0)


def indexed(groups):
    return (([layer, ordinal], row) for layer, rows in enumerate(groups) for ordinal, row in enumerate(rows))


def load_role(archive, role, budget):
    stem, data_sha, schema_sha = TABLES[role]
    root = 'world/ik_data/field/' + stem
    schema = Schema(reflected_member(archive, root + '.bfbs', schema_sha))
    body = reflected_member(archive, root + '.bin', data_sha)
    _, _, _, _, fields, _, groups = members_of(body, schema, budget)
    require(sum(len(group) for group in groups) == COUNTS[role], 'compass_stock_form_route_table_inventory_changed')
    return schema, fields, groups


def encounter_ids(fields, groups):
    name, species, form, low, high = (fields[key] for key in ('id', 'devNo', 'formNo', 'minLevel', 'maxLevel'))
    all_ids = Counter()
    selected, stock = {}, set()
    target_rows = 0
    for index, row in indexed(groups):
        identifier = text(row, name)
        all_ids[identifier] += 1
        key = (number(row, species, 7, 'i'), number(row, form, 7, 'i'))
        if key not in (TARGET, CONTROL):
            continue
        levels = tuple(number(row, field, 7, 'i') for field in (low, high))
        if not 1 <= levels[0] <= levels[1] <= 100:
            continue
        if key == TARGET:
            require(row.field(form['id'], 4) is not None, 'compass_stock_form_route_form_not_explicit')
            selected[identifier] = {'encounter_row_index': index, 'native_level_band': levels}
            target_rows += 1
        else:
            stock.add(identifier)
    require(target_rows == 11 and len(stock) == 18, 'compass_stock_form_route_exact_form_controls_changed')
    return {name: row for name, row in selected.items() if all_ids[name] == 1}, stock


def spawner_locations(schema, fields, groups, target, stock):
    _, key = spawner_key(fields)
    links = fields['encountDataInfoList']
    appearances = fields['appearanceSpawnerObjectInfoList']
    link = object_fields(schema, object_type(schema, links, 14, 15))
    appearance = object_fields(schema, object_type(schema, appearances, 14, 15))
    candidates = []
    for index, row in indexed(groups):
        positive = defaultdict(list)
        for peer in ids(row, links, 1024):
            amount = number(peer, link['weight'], 7, 'i')
            if amount > 0:
                positive[text(peer, link['encountDataId'])].append(amount)
        exact = sorted(identifier for identifier in target.keys() & positive.keys() if len(positive[identifier]) == 1)
        if not exact:
            continue
        for ordinal, obj in enumerate(ids(row, appearances, 64)):
            object_name = text(obj, appearance['objectName'])
            scene = stored_text(obj, appearance['createScenePath'])
            candidates.extend({'encounter_id': identifier, **target[identifier], 'spawner_id': text(row, key),
                               'spawner_row_index': index, 'appearance_ordinal': ordinal,
                               'appearance_object_name': object_name, 'declared_create_scene': scene,
                               'positive_target_weight': positive[identifier][0],
                               'has_exact_stock_fletchling_link': bool(stock & positive.keys()),
                               'target_is_only_positive_link': len(positive) == 1}
                              for identifier in exact)
            require(len(candidates) <= 512, 'compass_stock_form_route_candidate_bound')
    return candidates


def transform_locations(schema, fields, groups, names):
    point = fields['Position']
    axes = object_fields(schema, object_type(schema, point, 15))
    chosen = defaultdict(list)
    for index, row in indexed(groups):
        name = text(row, fields['Name'])
        if name not in names:
            continue
        child = row.child(point['id'], required=True)
        xyz = tuple(number(child, axes[axis], 11, 'f') for axis in 'XYZ')
        require(all(abs(value) <= 100_000 for value in xyz), 'compass_stock_form_route_transform_outside_bounds')
        chosen[name].append({'transform_row_index': index, 'original_xyz_float32_sha256': sha256(pack('<3f', *xyz)).hexdigest()})
    return chosen


def choose(candidates, transforms):
    admitted = [row | transforms[row['appearance_object_name']][0] for row in candidates
                if len(transforms.get(row['appearance_object_name'], ())) == 1]
    admitted.sort(key=lambda row: (row['declared_create_scene'] != TOKEN, row['appearance_object_name'] != STOCK_OBJECT,
                                   not row['has_exact_stock_fletchling_link'], not row['target_is_only_positive_link'],
                                   row['spawner_row_index'], row['appearance_ordinal'], row['encounter_row_index']))
    return (admitted[0] if admitted else None), len(admitted)


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 0.85
    analogue = released_report(ANALOGUE_JOB, ANALOGUE_SHA)
    exact, = (row for row in analogue['stock_form_candidates'] if tuple(row['species_form']) == TARGET)
    holder = released_report(HOLDER_JOB, HOLDER_SHA)
    edge = released_report(EDGE_JOB, EDGE_SHA)
    roster = released_report(ROSTER_JOB, ROSTER_REPORT_SHA)
    icon, = (row for row in roster['roster_phase_exact_ranges'] if row['complete_exact_owner'] == ROSTER_ICON)
    require(exact == {'species_form': list(TARGET), 'original_valid_level_rows_with_explicit_form': 11,
                      'native_personal_exact_key_present': True, 'base_flattened_pack_spelling_hash_indexed': True,
                      'exact_form_flattened_pack_spelling_hash_indexed': False}
            and edge['holder']['exact_named_empty_container_witness'] is True
            and holder['stock_holder_token'] == TOKEN and holder['stock_spawner_object_name'] == STOCK_OBJECT
            and icon['ordinal'] == 1706 and roster['live_species_identity_or_spawn_schedule_verified'] is False,
            'compass_stock_form_route_prior_authorities_changed')
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN and archive.packs.get(fnv(HOLDER_OWNER)) == OWNER_EXTENT,
                'compass_stock_form_route_exact_owners_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        _, fields, groups = load_role(archive, 'encounter', budget)
        target_ids, stock = encounter_ids(fields, groups)
        candidates = spawner_locations(*load_role(archive, 'spawner', budget), target_ids, stock)
        transforms = transform_locations(*load_role(archive, 'transform', budget),
                                         {row['appearance_object_name'] for row in candidates})
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == stamp,
                'compass_stock_form_route_source_scope_changed')
    selected, count = choose(candidates, transforms)
    anchored = selected is not None and selected['declared_create_scene'] == TOKEN
    budget.check()
    print(json.dumps({'kind': 'za_compass_stock_form_spawner_route', 'species_form': TARGET,
                      'source_analogue_receipt_sha256': ANALOGUE_SHA, 'unique_encounter_ids': len(target_ids),
                      'positive_encounter_spawner_appearance_joins': len(candidates), 'unique_transform_joins': count,
                      'selected_original_route': selected, 'authenticated_t1_holder_path': HOLDER if anchored else None,
                      'source_declared_holder_area_token': 't1' if anchored else None,
                      'holder_receipt_sha256': EDGE_SHA if anchored else None,
                      'wild_zone_1_roster_family_icon_read_verified': True, 'roster_receipt_sha256': ROSTER_REPORT_SHA,
                      'exact_scene_instance_pose_zone_or_live_form_verified': False,
                      'runtime_parameter_selection_verified': False, 'payload_output_bytes': 0}, allow_nan=False), flush=True)


def self_test():
    def row(name, scene, index, *, linked=False):
        return {'appearance_object_name': name, 'declared_create_scene': scene, 'spawner_row_index': [0, index],
                'appearance_ordinal': 0, 'encounter_row_index': [0, index], 'target_is_only_positive_link': not linked,
                'has_exact_stock_fletchling_link': linked}

    exact = row(STOCK_OBJECT, TOKEN, 3, linked=True)
    peer = row('other_t1_object', TOKEN, 1)
    overlap = row('ambiguous_transform', TOKEN, 0)
    wrong_scene = row('earlier_other_scene', 'other_scene', 0)
    trans = {name: [{'transform_row_index': [0, index]}] for index, name in enumerate(
        ('ambiguous_transform', 'other_t1_object', 'earlier_other_scene', STOCK_OBJECT))}
    trans['ambiguous_transform'].append({'transform_row_index': [0, 6]})
    chosen, count = choose([wrong_scene, peer, overlap, exact], trans)
    assert count == 3 and chosen == exact | {'transform_row_index': [0, 3]}
    assert choose([overlap], trans) == (None, 0)
    print('Synthetic stock-scene priority and unique-transform controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
