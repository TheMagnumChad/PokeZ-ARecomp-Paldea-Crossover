"""Resolve the five recorded room-relative scene strings against exact archive members."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_compose import object_graph
from violet_scene_dependencies import Archive, DATA, MAX_BYTES, MiB, _Budget, _Reader, archive_members, fnv
from violet_scene_room_family import ROOM, read_member, scene_witnesses
from violet_scene_stage import source_stamp
from violet_scene_station_assets import receipt
from violet_scene_subscene_fields import select_root


ROOM_PATH = 'world/scene/parts/field/room/'
RELATIVE = re.compile(r'\.\./([a-z0-9_]{1,64})/([a-z0-9_]{1,96})/([a-z0-9_]{1,96})\.trscn')
ROLES = ('obj', 'camera', 'area_col', 'event', 'scenario')
CHILD_COUNT = 5
DECODE_LIMIT = 12 * MiB


def path_plan(text, role):
    match = RELATIVE.fullmatch(text)
    if not match:
        raise ValueError('room_child_not_one_relative_room_path')
    room, group, file = match.groups()
    if file != f'{room}_{role}' or group != file + '_':
        raise ValueError('room_child_relative_family_changed')
    literal = ROOM_PATH + text[3:]
    stem = literal.removesuffix('.trscn')
    return {'literal_relative': text, 'catalogue_label_role': role,
            'normalized_room_sibling': literal, 'numbered_zero': stem + '_0.trscn',
            'numbered_one_report_only': stem + '_1.trscn'}


def witnessed_children(text_report, event):
    if (text_report['source_member'], text_report['source_decoded_sha256'], text_report['room_catalogue_token']) != (
            event['member_hash'], event['decoded_sha256'], ROOM) or not text_report['source_unchanged'] or (
            text_report['paths_normalized_or_followed']):
        raise ValueError('room_child_pointer_receipt_changed')
    rows = text_report['five_slot_zero_strings']
    if [row['node_index'] for row in rows] != list(range(CHILD_COUNT)) or any(
            row['slot'] != 0 or row['length'] != len(row['text']) for row in rows):
        raise ValueError('room_child_pointer_shape_changed')
    return [path_plan(row['text'], role) for row, role in zip(rows, ROLES)]


def candidate_rows(plan, owners):
    expected = 'arc/' + plan['numbered_zero'].replace('/', '') + '.trpak'
    kinds = ('normalized_room_sibling', 'numbered_zero', 'numbered_one_report_only')
    return {kind: {'path': plan[kind], 'hash': f'{fnv(plan[kind]):016x}',
                   'directory_owner_spellings': owners[fnv(plan[kind])],
                   'exact_number_zero_pack_spelling': owners[fnv(plan[kind])] == [expected]}
            for kind in kinds}


def choose(candidates):
    normal = candidates['normalized_room_sibling']
    owners = normal['directory_owner_spellings']
    if len(owners) == 1:
        return normal, 'semantic_room_sibling'
    if not owners and candidates['numbered_zero']['exact_number_zero_pack_spelling']:
        return candidates['numbered_zero'], 'catalogue_number_zero_alternate'
    return None, 'no_unambiguous_witness_or_explained_alternate'


def verify_paired_receipt(previous, plans, event, owners):
    rows = previous['children']
    if (previous['room_catalogue_token'] != ROOM or previous['event_sha256'] != event['decoded_sha256']
            or not previous['source_unchanged'] or len(rows) != CHILD_COUNT):
        raise ValueError('room_child_paired_receipt_changed')
    for old, plan in zip(rows, plans):
        if (old['literal_relative'], old['catalogue_label_role']) != (plan['literal_relative'], plan['catalogue_label_role']):
            raise ValueError('room_child_paired_witness_changed')
        now = candidate_rows(plan, owners)
        for kind, candidate in now.items():
            prior = old['path_candidates'][kind]
            if any(prior[key] != candidate[key] for key in ('path', 'hash', 'directory_owner_spellings')):
                raise ValueError('room_child_paired_owner_changed')
        literal, zero, one = (now[kind]['directory_owner_spellings'] for kind in
                              ('normalized_room_sibling', 'numbered_zero', 'numbered_one_report_only'))
        if literal or len(zero) != 1 or zero != one:
            raise ValueError('room_child_paired_requires_same_unique_numbered_owner')
    return rows


def paired_variant(archive, candidates, old):
    zero = candidates['numbered_zero']
    one = candidates['numbered_one_report_only']
    (pack,) = zero['directory_owner_spellings']
    _, _, member_hashes = archive.read_pack(pack)
    keys = [int(candidate['hash'], 16) for candidate in (zero, one)]
    if keys[0] == keys[1] or any(key not in member_hashes for key in keys):
        raise ValueError('room_child_numbered_pair_not_both_in_owner_pack')
    entries = [archive.member(pack, key, decode=False)[0] for key in keys]
    if any(not entry or entry['member_hash'] != candidate['hash'] for entry, candidate in zip(entries, (zero, one))):
        raise ValueError('room_child_numbered_pair_metadata_missing')
    zmeta, ometa = entries
    prior = old.get('scene') or {}
    empty_proven = (old.get('selected_path') == zero['path'] and prior.get('root_objects') == 0
                   and prior.get('decoded_size_declared') == 100 and bool(prior.get('decoded_sha256')))
    if empty_proven and any(prior[key] != zmeta[key] for key in ('encoding', 'encoded_bytes', 'decoded_size_declared')):
        raise ValueError('room_child_known_empty_member_metadata_changed')
    zero_is_100 = zmeta['decoded_size_declared'] == 100
    info = {'verified_numbered_pair_metadata': entries, 'numbered_zero_prior_empty_verified': empty_proven,
            'numbered_zero_100_byte_content_unclassified': zero_is_100 and not empty_proven}
    if zero_is_100 and 100 < ometa['decoded_size_declared'] <= MAX_BYTES and ometa['encoding'] in ('stored', 'oodle'):
        reason = ('numbered_one_larger_than_verified_empty_zero' if empty_proven
                  else 'numbered_one_larger_than_unclassified_100_byte_zero')
        return one, reason, info
    return zero, 'numbered_zero_verified_same_owner_pair', info


def classify(payload, path, budget):
    known, shape = scene_witnesses(payload, path, budget)
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, 256, required=True)
    labels = Counter(node[1].decode('ascii', 'replace') for node in object_graph(reader, roots).values())
    fields = {'model_component_count': labels['trinity_ModelComponent'],
              'collision_component_count': labels['trinity_CollisionComponent'],
              'camera_like_labels': sorted(label for label in labels if 'camera' in label.casefold()),
              'spawn_like_labels': sorted(label for label in labels if re.search(r'spawn|entry|entrance|warp', label, re.I)),
              'typed_component_path_witnesses': known, 'reachable_type_counts': dict(labels)}
    return dict(shape, **fields)


def audit(archive, plans, prior_root, owners, budget, *, paired_rows=None):
    result = []
    decoded_bytes = 0
    attempts = 0
    decoded = {}
    for index, plan in enumerate(plans):
        budget.check()
        candidates = candidate_rows(plan, owners)
        selected, reason = choose(candidates)
        row = {**plan, 'path_candidates': candidates, 'resolution': reason}
        result.append(row)
        if paired_rows is not None:
            try:
                selected, row['resolution'], metadata = paired_variant(archive, candidates, paired_rows[index])
                row.update(metadata)
            except (KeyError, ValueError) as failure:
                budget.check()
                code = str(failure) if re.fullmatch(r'[a-z_]{4,80}', str(failure)) else None
                row.update(status='numbered_pair_owner_or_metadata_refused', refusal=code)
                continue
        if selected is None:
            continue
        (pack,) = selected['directory_owner_spellings']
        key = int(selected['hash'], 16)
        row['selected_path'] = selected['path']
        row['selected_owner_pack'] = pack
        try:
            _, _, keys = archive.read_pack(pack)
            for candidate in candidates.values():
                if candidate['directory_owner_spellings'] == [pack]:
                    candidate['exact_hash_present_in_selected_owner'] = int(candidate['hash'], 16) in keys
            if key not in keys:
                row['status'] = 'selected_hash_absent_from_owner_pack'
                continue
            identity = (pack, key)
            if identity in decoded:
                row['status'] = 'already_decoded_exact_child'
                row['scene'] = decoded[identity]
                continue
            attempts += 1
            meta, payload, error = read_member(archive, pack, key, DECODE_LIMIT - decoded_bytes)
            if error:
                row['status'] = error
                continue
            decoded_bytes += len(payload)
            if meta['decoded_sha256'] == prior_root['decoded_sha256']:
                summary = dict(meta, same_payload_as_event_root=True)
                row['status'] = 'same_payload_event_cycle'
            else:
                summary = dict(meta, **classify(payload, selected['path'], budget), same_payload_as_event_root=False)
                row['status'] = ('exact_child_scene_envelope_validated' if summary['root_objects']
                                 else 'exact_child_scene_envelope_empty')
            decoded[identity] = summary
            row['scene'] = summary
        except (KeyError, ValueError):
            budget.check()
            row['status'] = 'child_owner_bounds_or_scene_shape_refused'
    return {'children': result, 'scene_decode_attempts': attempts, 'unique_child_payloads_reported': len(decoded),
            'decoded_payload_bytes': decoded_bytes, 'maximum_scene_decodes': CHILD_COUNT,
            'at_most_one_alternate_selected_per_witness': True}


def main():
    if sys.argv[1:] not in ([], ['--paired-owner']):
        raise ValueError('expected_optional_paired_owner_mode')
    event = select_root(receipt(DATA / 'violet-room-family-a-t04-i01-01.json'))
    plans = witnessed_children(receipt(DATA / 'violet-room-subscene-text-a-t04-i01-01.json'), event)
    source = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = source_stamp(source)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    wanted = {fnv(plan[kind]) for plan in plans
              for kind in ('normalized_room_sibling', 'numbered_zero', 'numbered_one_report_only')}
    owners = archive_members(source, before[0], wanted, budget)
    paired_rows = None
    if sys.argv[1:]:
        previous = receipt(DATA / 'violet-room-child-closure-a-t04-i01-01.json')
        paired_rows = verify_paired_receipt(previous, plans, event, owners)
    with source.open('rb') as stream:
        result = audit(Archive(source, stream, budget), plans, event, owners, budget, paired_rows=paired_rows)
    if source_stamp(source) != before:
        raise ValueError('room_child_source_changed_during_probe')
    result.update(room_catalogue_token=ROOM, event_sha256=event['decoded_sha256'], source_unchanged=True,
                  previous_paired_directory_evidence_rechecked=paired_rows is not None,
                  live_entry_verified=False, traversable_room_verified=False)
    name = 'violet-room-child-closure-a-t04-i01-02.json' if paired_rows is not None else 'violet-room-child-closure-a-t04-i01-01.json'
    with (DATA / name).open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'literal_subscene_witnesses': len(plans), 'scene_decode_attempts': result['scene_decode_attempts'],
                      'child_statuses': dict(Counter(row.get('status', row['resolution']) for row in result['children'])),
                      'live_entry_verified': False, 'traversable_room_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'room_child_closure_failed': type(error).__name__, 'reason': code}), flush=True)
        raise SystemExit(1) from None
