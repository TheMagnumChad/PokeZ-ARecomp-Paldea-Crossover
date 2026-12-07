"""Verify retained Mother motion-owner reads and one exact motion descriptor."""

import json
from pathlib import PurePosixPath
import re
from time import monotonic

from violet_mother_message_companion import candidate_reads
from violet_mother_message_table import DATA, IMAGE, TRACE_SHA, accepted_trace, source_stamp
from violet_mother_model_paths import ACTOR_LABEL, MODEL_LABEL, OWNER_REPORT_SHA, verified_json
from violet_mother_model_root import PROOF_SHA, accepted_model
from violet_scene_academy_render_closure import exact_encoded_sha
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_render_compare import root_signature
from violet_scene_room_family import read_member
from za_native_station_asset_identity import member_coverage


DESCRIPTOR = f'chara/motion_cc_base/{ACTOR_LABEL}/{MODEL_LABEL}.trmdt'
MOTION_OWNER = 'arc/charamotion_cc_basetr0880_mothertr0880_00.trmdt.trpak'
FACE_OWNER = 'arc/charamotion_trtr0880_mothertr0880_00_head00.trspb.trpak'
OBSERVED = {MOTION_OWNER: (7185416592, 1299184, 324, 41018), FACE_OWNER: (7199623120, 1567920, 326, 41019)}
DESCRIPTOR_CAP = 128 * 1024
RESOURCE = re.compile(r'(?:\.\./){0,8}(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tranm|tracp|tracl|tracn|tracs|trspb|trskl)')


def accepted_owners():
    catalogue = verified_json('violet-native-bedroom-mother-owner-catalogue-01.json', OWNER_REPORT_SHA)
    model = accepted_model()
    if (catalogue['source_unchanged'] is not True or catalogue['joined_identifiers'] != [MODEL_LABEL, ACTOR_LABEL]
            or catalogue['pack_payloads_read'] != 0 or catalogue['exact_model_label_witness']['name'] != MODEL_LABEL
            or f"arc/{DESCRIPTOR.replace('/', '')}.trpak" != MOTION_OWNER
            or not any((row['ordinal'], row['millis']) == (325, 41018)
                       for row in model['complete_encoded_member_read_in_kitchen_trace']['baseline_reads'])):
        raise ValueError('mother_motion_exact_retained_actor_context_changed')
    found = [row for row in catalogue['candidate_owners'] if row['owner'] in OBSERVED]
    if len(found) != 2 or {row['owner'] for row in found} != OBSERVED.keys() or any(
            (row['pack_archive_start'], row['indexed_pack_span']) != OBSERVED[row['owner']][:2] for row in found):
        raise ValueError('mother_motion_named_owner_spans_changed')


def verify_owner_reads(archive, trace):
    proof = {}
    for owner, (start, width, ordinal, millis) in OBSERVED.items():
        if archive.packs.get(fnv(owner)) != (start, width):
            raise ValueError('mother_motion_live_owner_index_interval_changed')
        scoped, crossing = candidate_reads(archive.end - archive.start, (start, width), trace)
        expected = [(ordinal, start, start + width, millis)]
        if scoped != expected or crossing:
            raise ValueError('mother_motion_original_kitchen_owner_coverage_changed')
        proof[owner] = {'owner_archive_start': start, 'indexed_pack_span': width, 'full_read_ordinal': ordinal,
                        'observer_millis': millis, 'full_single_read': True}
    return proof


def descriptor_shape(payload, budget):
    try:
        root = _Reader(memoryview(payload), budget).root
    except ValueError:
        budget.check()
        return {'flatbuffer_root_envelope_observed': False}
    roots = direct_strings(root) if len(root.slots) <= 24 else {}
    references = [{'slot': slot, 'literal': value, 'suffix': PurePosixPath(value).suffix}
                  for slot, value in sorted(roots.items()) if RESOURCE.fullmatch(value)]
    return {'flatbuffer_root_envelope_observed': True, 'root': root_signature(root), 'direct_path_pointers': references,
            'motion_path_roles_verified': False}


def exact_descriptor(archive, owners, proof, budget):
    row = {'logical_path_candidate': DESCRIPTOR, 'member_hash': f'{fnv(DESCRIPTOR):016x}', 'catalogue_owners': owners}
    if owners != [MOTION_OWNER]:
        return dict(row, status='no_exact_membership_in_witnessed_motion_owner')
    observed = proof[MOTION_OWNER]
    start, width = observed['owner_archive_start'], observed['indexed_pack_span']
    ordinal, millis = observed['full_read_ordinal'], observed['observer_millis']
    archive.read_pack(MOTION_OWNER, maximum_width=width)
    root, _ = archive.member(MOTION_OWNER, fnv(DESCRIPTOR), decode=False)
    if not root or root['pack'] != MOTION_OWNER or root['member_hash'] != row['member_hash']:
        raise ValueError('mother_motion_exact_descriptor_metadata_not_found')
    coverage = member_coverage(archive, MOTION_OWNER, DESCRIPTOR, [(ordinal, start, start + width, millis)])
    if not coverage or coverage['encoded_size'] != root['encoded_bytes']:
        raise ValueError('mother_motion_exact_descriptor_not_fully_covered')
    row.update(member=root, native_complete_encoded_coverage=coverage,
               encoded_sha256=exact_encoded_sha(archive, MOTION_OWNER, DESCRIPTOR, root))
    if not 0 < root['decoded_size_declared'] <= DESCRIPTOR_CAP or root['encoding'] not in ('stored', 'oodle'):
        return dict(row, status='exact_descriptor_outside_bounded_decode_scope')
    decoded, payload, reason = read_member(archive, MOTION_OWNER, fnv(DESCRIPTOR), DESCRIPTOR_CAP)
    if reason or len(payload) != root['decoded_size_declared'] or any(decoded[key] != value for key, value in root.items()):
        raise ValueError('mother_motion_exact_descriptor_decode_refused')
    return dict(row, member=decoded, status='one_exact_motion_descriptor_decoded', observed_shape=descriptor_shape(payload, budget))


def main():
    accepted_owners()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    key = fnv(DESCRIPTOR)
    owners = archive_members(IMAGE, before[0], {key}, budget)[key]
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        proof = verify_owner_reads(archive, trace)
        row = exact_descriptor(archive, owners, proof, budget)
        if not set(archive.opened) <= {MOTION_OWNER}:
            raise ValueError('mother_motion_unexpected_owner_payload_read')
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_motion_source_changed')
    result = {'kind': 'violet_mother_motion_root_preflight', 'accepted_named_owner_catalogue_sha256': OWNER_REPORT_SHA,
              'accepted_model_path_proof_sha256': PROOF_SHA, 'native_kitchen_trace_sha256': TRACE_SHA,
              'native_model_read_ordinal_between_motion_owners': 325, 'full_original_kitchen_owner_reads': proof,
              'descriptor': row, 'source_unchanged': True,
              'decoded_members': int(row['status'] == 'one_exact_motion_descriptor_decoded'),
              'motion_format_schema_verified': False, 'native_scheduler_binding_verified': False,
              'native_played_pose_verified': False, 'face_payloads_decoded': 0, 'staged_files': 0}
    with (DATA / 'violet-native-mother-motion-root-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'observed_full_native_owner_ranges': len(proof), 'descriptor_status': row['status'],
                      'decoded_members': result['decoded_members'], 'face_payloads_decoded': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_motion_root_preflight_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
