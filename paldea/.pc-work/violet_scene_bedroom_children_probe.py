"""Inspect the two exact object and event children proved by the native bedroom parent."""

from hashlib import sha256
import json
import re
from time import monotonic

from violet_scene_academy_event_probe import inspect_event, role
from violet_scene_bedroom_owner_probe import (
    ATTRIBUTION_SHA, DATA, FRAME, FRAME_SHA, IMAGE, OWNER, PARENT, ROOM, ROOM_PREFIX, RUN, TRACE_LIMIT,
    Archive, MiB, _Budget, accepted_reads, archive_members, bounded, direct_dependencies, fnv, member_coverage,
    read_member, receipt, source_stamp,
)


PARENT_SHA = '69b2faa62134f59c59c00905c145e18c8c6f8dda05e40b54bc7f18c1048ad083'
TARGETS = {'obj': (0xfa9d08ca294cbc81, 1716, 7308), 'event': (0x5f2628d98ee69a1f, 1819, 4964)}
ASSET_SUFFIX = {'trinity_ModelComponent': '.trmdl', 'trinity_CollisionComponent': '.trcol'}
EVENT_NAME = re.compile(r'(?:^|[_/-])(?:ev(?:ent)?[0-9_/-]|scenario[_/-]|a_t01_i01(?:[_/-]|$))|intro|prologue|wake.?up|get.?up|bedroom', re.I)
EVENT_ID = re.compile(r'(?:[A-Fa-f0-9]{16}|[EeCc][A-Fa-f0-9]{16})')
EXTERNAL_PACK_LIMIT = 4
PATH_LIMIT = 48


def target_path(role_name, number=0):
    stem = f'{ROOM}_{role_name}'
    return f'{ROOM_PREFIX}{ROOM}/{stem}_/{stem}_{number}.trscn'


def select_targets(parent):
    owner = parent['phase_owner']
    pointers = parent['nested_typed_pointers']
    if (parent['source_unchanged'] is not True or parent['native_phase'] != RUN.name or parent['native_frame'] != FRAME
            or parent['native_frame_sha256'] != FRAME_SHA or parent['archive_attribution_sha256'] != ATTRIBUTION_SHA
            or parent['logical_path'] != PARENT or parent['member']['pack'] != OWNER or owner['owner'] != OWNER
            or not parent['complete_encoded_member_read_witness']['baseline_reads']
            or parent['scene']['root_objects'] != 6 or len(pointers) != 6):
        raise ValueError('bedroom_child_parent_scope_changed')
    dependencies = parent['catalogued_dependencies']
    result = {}
    for role_name, (key, encoded, size) in TARGETS.items():
        path, alternate = (target_path(role_name, number) for number in (0, 1))
        witnesses = [row for row in pointers if row['component'] == 'SubScene' and row['slot'] == 0
                     and path in row['candidate_paths'] and alternate in row['candidate_paths']]
        exact, alternate_row = ([row for row in dependencies if row['path'] == expected] for expected in (path, alternate))
        if len(witnesses) != 1 or len(exact) != 1 or len(alternate_row) != 1 or fnv(path) != key:
            raise ValueError('bedroom_child_exact_parent_paths_changed')
        row, variant = exact[0], alternate_row[0]
        member = row['same_owner_exact_member_metadata']
        if (row['catalogue_owners'] != [OWNER] or row['member_hash'] != f'{key:016x}'
                or (member['pack'], member['member_hash'], member['encoded_bytes'], member['decoded_size_declared'])
                != (OWNER, row['member_hash'], encoded, size) or member['encoding'] != 'oodle'
                or variant['catalogue_owners'] != [OWNER] or variant['member_hash'] != f'{fnv(alternate):016x}'
                or variant['same_owner_exact_member_metadata']['pack'] != OWNER
                or variant['same_owner_exact_member_metadata']['member_hash'] != variant['member_hash']):
            raise ValueError('bedroom_child_exact_owner_or_member_metadata_changed')
        result[role_name] = {'path': path, 'key': key, 'member': member, 'parent_typed_subscene_pointer': witnesses[0],
                             'numbered_one_metadata_only': variant}
    return result


def event_witness(text):
    known = role(text)
    if known:
        return known
    if EVENT_ID.fullmatch(text):
        return 'opaque_event_or_script_id_candidate'
    if re.fullmatch(r'[A-Za-z0-9_.:/-]{1,160}', text) and EVENT_NAME.search(text):
        return 'opening_or_room_event_name_candidate'
    return None


def dependency_bindings(image, size, archive, object_shape, event_info, budget):
    typed = []
    for row in object_shape['typed_component_path_witnesses']:
        suffix = ASSET_SUFFIX.get(row['role'])
        if suffix:
            typed.append({'component': row['role'], 'candidate_paths': [path for path in row['candidate_paths'] if path.endswith(suffix)]})
    scripts = sorted({row['literal'] for row in event_info['component_pointer_witnesses']
                      if row['witness_kind'] == 'script_reference' and row['literal'].startswith('script/')})
    paths = {path for row in typed for path in row['candidate_paths']} | set(scripts)
    if len(paths) > PATH_LIMIT or len({fnv(path) for path in paths}) != len(paths):
        raise ValueError('bedroom_child_direct_dependency_bound')
    catalogue = archive_members(image, size, {fnv(path) for path in paths}, budget) if paths else {}
    external = set()
    for row in typed:
        row['catalogue_matches'] = [{'path': path, 'owners': catalogue[fnv(path)]} for path in row['candidate_paths']]
        hits = [(path, catalogue[fnv(path)][0]) for path in row['candidate_paths'] if len(catalogue[fnv(path)]) == 1]
        if len(hits) != 1 or any(len(catalogue[fnv(path)]) > 1 for path in row['candidate_paths']):
            row['status'] = 'no_single_hash_path_with_unique_owner'
            continue
        path, owner = hits[0]
        key = fnv(path)
        row.update(logical_path=path, owner=owner, member_hash=f'{key:016x}')
        if owner != OWNER:
            interval = archive.packs.get(fnv(owner))
            if (owner not in external and len(external) >= EXTERNAL_PACK_LIMIT) or interval is None or interval[1] > 4 * MiB:
                row['status'] = 'unique_catalogue_owner_outside_metadata_read_bound'
                continue
            external.add(owner)
        try:
            entry, _ = archive.member(owner, key, decode=False)
        except (KeyError, ValueError):
            budget.check()
            row['status'] = 'catalogue_owner_metadata_read_refused'
            continue
        if entry is None or entry['member_hash'] != row['member_hash']:
            row['status'] = 'catalogue_owner_member_absent'
        else:
            row.update(status='exact_typed_member_metadata', member=entry)
    return typed, [{'literal': path, 'catalogue_owners': catalogue[fnv(path)]} for path in scripts], len(external)


def main():
    raw, _ = bounded(DATA / 'violet-native-bedroom-owner-witness-01.json', 128 * 1024)
    if sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError('bedroom_child_accepted_parent_sha_changed')
    parent = json.loads(raw)
    targets = select_targets(parent)
    trace_raw, _ = bounded(RUN / 'romfs-reads.log', TRACE_LIMIT)
    native_raw, _ = bounded(RUN / 'receipt.json', 64 * 1024)
    native = json.loads(native_raw)
    trace = native['archive_trace']
    if sha256(trace_raw).hexdigest() != trace['trace_sha256'] or trace['trace_sha256'] != parent['native_trace_sha256']:
        raise ValueError('bedroom_child_native_trace_sha_changed')
    reads = accepted_reads(trace_raw, parent['phase_owner'], trace)
    current = receipt(DATA / 'input-receipt.json')
    index_raw, _ = bounded(IMAGE.parent / 'index.json', 64 * MiB)
    if (current['violet_version'] != '4.0.0' or not current['both_inputs_ready'] or not current['source_files_unchanged']
            or sha256(index_raw).hexdigest() != native['bound_sha256']['source_romfs_index']):
        raise ValueError('bedroom_child_mounted_violet_index_changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    directory = archive_members(IMAGE, stamp[0], {item['key'] for item in targets.values()}, budget)
    if any(owners != [OWNER] for owners in directory.values()):
        raise ValueError('bedroom_child_unique_catalogue_owner_changed')
    results = {}
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        phase = parent['phase_owner']
        if archive.packs.get(fnv(OWNER)) != (phase['pack_archive_start'], phase['indexed_pack_span']):
            raise ValueError('bedroom_child_native_owner_interval_changed')
        for role_name, planned in targets.items():
            path, key, expected = (planned[field] for field in ('path', 'key', 'member'))
            if archive.member(OWNER, key, decode=False)[0] != expected:
                raise ValueError('bedroom_child_read_metadata_changed')
            observed, payload, error = read_member(archive, OWNER, key, expected['decoded_size_declared'])
            if error or len(payload) != expected['decoded_size_declared']:
                raise ValueError('bedroom_child_exact_decode_refused')
            shape, nested = direct_dependencies(payload, path, budget)
            results[role_name] = {'logical_path': path, 'member': observed, 'parent_typed_subscene_pointer': planned['parent_typed_subscene_pointer'],
                                  'numbered_one_metadata_only': planned['numbered_one_metadata_only'], 'scene': shape,
                                  'nested_direct_pointers': nested, 'native_phase_complete_encoded_member_read': member_coverage(archive, OWNER, path, reads)}
            if role_name == 'event':
                results[role_name]['static_event_witnesses'] = inspect_event(payload, budget, classify=event_witness)
        assets, script_owners, external_owners = dependency_bindings(
            IMAGE, stamp[0], archive, results['obj']['scene'], results['event']['static_event_witnesses'], budget)
    if source_stamp(IMAGE) != stamp:
        raise ValueError('bedroom_child_source_changed_during_read')
    result = {'parent_receipt_sha256': PARENT_SHA, 'native_frame': FRAME, 'native_frame_sha256': FRAME_SHA,
              'owner': OWNER, 'children': results, 'typed_object_asset_bindings': assets, 'direct_event_script_catalogue': script_owners,
              'decoded_scene_members': len(results), 'external_owner_metadata_packs_opened': external_owners,
              'native_first_event_dispatch_verified': False, 'source_unchanged': True}
    with (DATA / 'violet-native-bedroom-children-witness-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'decoded_scene_members': len(results), 'exact_model_collision_bindings': sum(
        row['status'] == 'exact_typed_member_metadata' for row in assets), 'direct_event_witnesses': results['event']['static_event_witnesses']['matching_pointer_count'],
        'native_first_event_dispatch_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_bedroom_children_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
