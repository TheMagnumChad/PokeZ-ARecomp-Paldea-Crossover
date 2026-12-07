"""Summarize exact names in the verified Hotel spawner's 108 placement root slots."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import re
from time import monotonic

from probe_world_resources import _Budget, _Reader, vector
from violet_scene_bedroom_mother_actor import MAX_PAYLOAD
from violet_scene_compose import OBJECT_LIMIT
from violet_scene_enrollment_attribution import bounded
from violet_scene_stage import source_stamp
from za_native_hotel_actor_spawner_join import ACTOR_SHA, CENSUS_SHA, ROOT_COUNT, ROOT_TYPE
from za_native_hotel_npc_control import IMAGE, PATH, read_verified_member
from za_native_hotel_npc_template import SPAWNER_SHA
from za_native_hotel_pose import storage_widths
from za_native_trace_packs import PRIVATE


PRIOR = PRIVATE / 'runs/paldea-unified-za-hotel-actor-spawner-join-01/child.log'
PRIOR_SHA = '0f2f2234c39891fc35aba1de914a8688b5b90da4254e8939e13912da2608424d'
NAME = re.compile(r'spawner_t1_i001_([a-z][a-z0-9_]{0,47})_([0-9]{6})_([0-9]{2})\Z')
REPRESENTATIVE = ('rival_main', '010600')
PREFIX_SAMPLES, ID_SAMPLES, MAX_GROUP_ROOTS = 16, 4, 4


def accepted_join():
    raw, _ = bounded(PRIOR, 16 * 1024)
    if sha256(raw).hexdigest() != PRIOR_SHA:
        raise ValueError('Use the exact prior bounded direct-slot result')
    report = json.loads(raw)
    if ((report['spawner_path'], report['covered_member_sha256'], report['actor_member_proof_sha256'],
         report['spawner_census_sha256']) != (PATH, SPAWNER_SHA, ACTOR_SHA, CENSUS_SHA)
            or (report['root_instances_checked'], report['direct_nodes_checked'],
                report['instances_with_exact_placement_template_glue_and_trigger']) != (ROOT_COUNT, 3 * ROOT_COUNT, ROOT_COUNT)
            or any(report['unparsed_nested_payloads_by_type'].values())
            or any(row['matches'] for row in report['match_families'].values())):
        raise ValueError('The original repeated shape or bounded negative join changed')


def root_name(reader, at):
    obj = reader.table(at)
    if reader.raw_string(obj.pointer(0, required=True)) != ROOT_TYPE:
        raise ValueError('Expected the verified ObjectTemplate root type')
    width, start = vector(obj, 1, 1, MAX_PAYLOAD)
    nested = _Reader(reader.data[start:start + width], reader.budget)
    table = nested.root
    pointer = table.pointer(0, required=True)
    if storage_widths(table).get(0) != 4 or pointer < table.at + table.byte_size:
        raise ValueError('The verified direct placement-name slot changed')
    return nested.raw_string(pointer).decode('ascii', errors='replace')


def root_names(payload, budget):
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, OBJECT_LIMIT, required=True)
    if len(roots) != ROOT_COUNT or len(set(roots)) != ROOT_COUNT:
        raise ValueError('Expected exactly 108 distinct original placement roots')
    for at in roots:
        yield root_name(reader, at)


def summarize(names):
    groups = defaultdict(list)
    prefixes = defaultdict(Counter)
    unmatched = 0
    for ordinal, text in enumerate(names):
        match = NAME.fullmatch(text)
        if match is None:
            unmatched += 1
            continue
        prefix, identifier, instance = match.groups()
        groups[prefix, identifier].append((ordinal, instance))
        prefixes[prefix][identifier] += 1
    examples = []
    for prefix, ids in sorted(prefixes.items(), key=lambda row: (-sum(row[1].values()), row[0]))[:PREFIX_SAMPLES]:
        examples.append({'prefix': prefix, 'roots': sum(ids.values()), 'distinct_numeric_ids': len(ids),
                         'numeric_id_count_samples': [{'id': value, 'roots': count} for value, count in ids.most_common(ID_SAMPLES)]})
    eligible = [key for key, entries in groups.items() if 1 <= len(entries) <= MAX_GROUP_ROOTS
                and len({instance for _, instance in entries}) == len(entries)]
    key = min(eligible, key=lambda pair: (pair != REPRESENTATIVE, len(groups[pair]), pair), default=None)
    candidate = None
    if key is not None:
        prefix, identifier = key
        candidate = {'prefix': prefix, 'numeric_id': identifier, 'roots': len(groups[key]),
                     'root_ordinals': [ordinal for ordinal, _ in groups[key]],
                     'instance_suffixes': [instance for _, instance in groups[key]]}
    return {'grammar_matched_roots': sum(map(len, groups.values())), 'other_roots': unmatched,
            'distinct_prefixes': len(prefixes), 'distinct_prefix_id_groups': len(groups),
            'prefix_count_samples': examples, 'eligible_narrow_groups': len(eligible),
            'proposed_isolation_candidate': candidate, 'actor_or_runtime_activation_proven': False}


def main():
    accepted_join()
    budget = _Budget()
    budget.deadline = monotonic() + 12
    member, payload, _, stamp = read_verified_member(budget)
    if member['decoded_sha256'] != SPAWNER_SHA or sha256(payload).hexdigest() != SPAWNER_SHA:
        raise ValueError('Use the same verified stock Hotel spawner member')
    report = summarize(root_names(payload, budget))
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The stock scene changed during the bounded name survey')
    print(json.dumps({'spawner_path': PATH, 'spawner_sha256': SPAWNER_SHA, 'prior_join_sha256': PRIOR_SHA,
                      'root_name_slots_inspected': ROOT_COUNT, 'decoded_members': 1, **report}, indent=2), flush=True)


if __name__ == '__main__':
    main()
