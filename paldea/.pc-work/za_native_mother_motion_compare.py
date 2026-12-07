"""Compare the two exact observed base-motion descriptors without opening any clip."""

from hashlib import sha256
import json
from pathlib import PurePosixPath
from posixpath import join, normpath
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv
from violet_mother_model_paths import verified_json
from violet_mother_motion_root import DESCRIPTOR, MOTION_OWNER, OBSERVED, RESOURCE, descriptor_shape, verify_owner_reads
from violet_mother_motion_slot import (PAYLOAD_SHA, ROOT_REPORT_SHA, accepted_descriptor, nonoverlapping,
                                        slot_topology, string_shape, table_blocks)
from violet_mother_message_table import IMAGE as VIOLET, accepted_trace
from violet_scene_dependencies import Archive, archive_members
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_actor_member import MOTION as NAVEEN, MOTION_PACK
from za_native_hotel_actor_spawner_join import ACTOR_REPORT, ACTOR_SHA
from za_native_hotel_pose import pointer_view, storage_widths
from za_native_lechonk_personal import exact_report
from za_native_mother_redirect_preflight import STOCK, stock_evidence
from za_native_station_asset_identity import member_coverage
from za_native_station_threshold_trace import read_history
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE


NATIVE_SPAN = (729_635_568, 2_144_288)
NATIVE_READ = (1039, NATIVE_SPAN[0], sum(NATIVE_SPAN), 18614)
DONOR_SLOT_SHA = '2694c885847e83d56348d57a9a4c5403f62fef0bbea5c8195f47b02caf49da55'
REDIRECT = PRIVATE / 'runs/paldea-unified-za-mother-redirect-preflight-01/child.log'
REDIRECT_SHA = '3c1a85369d946ec7310f0a52b2250b801c7f11f8c31178aacf3905eb8e8d6090'


def scoped_motion(archive, owner, path, span, reads, expected):
    if archive.packs.get(fnv(owner)) != span:
        raise ValueError('The independently observed base-motion owner extent changed')
    archive.read_pack(owner, maximum_width=span[1])
    entry, payload, reason = read_member(archive, owner, fnv(path), expected['decoded_size_declared'])
    coverage = member_coverage(archive, owner, path, reads)
    if (reason or entry is None or any(entry[k] != v for k, v in expected.items())
            or not coverage or coverage['encoded_size'] != entry['encoded_bytes']
            or archive.total_read != span[1] or len(archive.opened) != 1):
        raise ValueError('The exact base-motion descriptor identity, full coverage or read bound changed')
    return payload


def slot_zero(payload, budget):
    root = _Reader(memoryview(payload), budget).root
    if storage_widths(root).get(0) != 4:
        return {'kind': 'absent_or_not_a_four_byte_field'}, None
    protected = [('root_offset', 0, 4), *table_blocks(root)]
    if not nonoverlapping(protected):
        raise ValueError('The descriptor fields overlap the root or vtable')
    try:
        at = root.pointer(0, required=True)
    except ValueError:
        budget.check()
        return {'kind': 'no_bounded_forward_target'}, None
    if at < root.at + root.byte_size or not nonoverlapping([*protected, ('target', at, at + 4)]):
        return {'kind': 'no_disjoint_forward_target'}, None
    text = string_shape(root.reader, at, protected)
    if text is not None:
        if text['string_bytes'] == 0:
            return {'kind': 'empty_string_or_vector_candidate'}, None
        return {'kind': 'length_prefixed_string', 'bytes': text['string_bytes']}, root.reader.raw_string(at)
    kind, child = pointer_view(root, 0, 4)
    if kind == 'table' and nonoverlapping([*protected, *table_blocks(child)]):
        return {'kind': 'bounded_table_candidate', 'present_slots': sorted(storage_widths(child))}, None
    return {'kind': 'unresolved_target_shape'}, None


def exact_refs(image, size, descriptor, shape, budget):
    scoped = {}
    for row in shape['direct_path_pointers']:
        literal = row['literal']
        path = literal if literal.startswith(('chara/', 'ik_chara/')) else normpath(join(
            PurePosixPath(descriptor).parent.as_posix(), literal))
        if path.startswith(('chara/', 'ik_chara/')) and RESOURCE.fullmatch(path):
            scoped[row['slot']] = (row['suffix'], fnv(path))
    if len(scoped) > 4:
        raise ValueError('Rooted motion resource scope exceeded')
    owners = archive_members(image, size, {key for _, key in scoped.values()}, budget) if scoped else {}
    return [{'slot': slot, 'resource_suffix': suffix, 'unique_original_directory_owner': len(owners[key]) == 1}
            for slot, (suffix, key) in sorted(scoped.items())]


def prerequisites():
    donor, owner_proof = accepted_descriptor()
    topology = verified_json('violet-native-mother-motion-slot-01.json', DONOR_SLOT_SHA)
    rig = exact_report(REDIRECT, REDIRECT_SHA)['main_rig']
    native = exact_report(ACTOR_REPORT, ACTOR_SHA)['members']['base_motion']
    if (topology['accepted_motion_root_receipt_sha256'] != ROOT_REPORT_SHA or topology['member'] != donor['member']
            or topology['root_slot_0']['classification'] != 'direct_string'
            or rig['status'] != 'exact_main_rig_reference_and_read_coverage'
            or rig['name_vector_comparison'] != [{'vector_and_name_slots': [1, 0], 'native_count': 156,
                'donor_count': 165, 'shared_names': 78, 'identical_order': False}]
            or (native['logical_path'], native['owner_pack']) != (NAVEEN, MOTION_PACK)
            or native['status'] != 'exact_member_with_complete_occupied_request'
            or native['archive_member']['decoded_size_declared'] != 72):
        raise ValueError('Expected the exact previous descriptor and rig evidence')
    stock_evidence()
    if read_history(STOCK)[1038] != (PACK_ARCHIVE.encode('ascii'), *NATIVE_SPAN, 18614):
        raise ValueError('The exact root-46 motion owner request changed')
    return donor, owner_proof, topology, native['archive_member']


def main():
    donor, proof, old_shape, stock = prerequisites()
    za = INPUT / 'za/romfs.bin'
    budget = _Budget()
    budget.deadline = monotonic() + 16
    donor_start, donor_size, ordinal, ms = OBSERVED[MOTION_OWNER]
    source_values = ((VIOLET, DESCRIPTOR, MOTION_OWNER, (donor_start, donor_size),
                      (ordinal, donor_start, donor_start + donor_size, ms), donor['member']),
                     (za, NAVEEN, MOTION_PACK, NATIVE_SPAN, NATIVE_READ, stock))
    trace = accepted_trace()
    results, strings = [], []
    for image, path, owner, span, read, expected in source_values:
        stamp = source_stamp(image)
        if archive_members(image, stamp[0], [fnv(path)], budget)[fnv(path)] != [owner]:
            raise ValueError('The exact original motion member owner changed')
        with image.open('rb') as stream:
            archive = Archive(image, stream, budget)
            if image == VIOLET and verify_owner_reads(archive, trace) != proof:
                raise ValueError('The original kitchen motion archive evidence changed')
            payload = scoped_motion(archive, owner, path, span, [read], expected)
        shape = descriptor_shape(payload, budget)
        if not shape['flatbuffer_root_envelope_observed']:
            raise ValueError('A known bounded base-motion root did not structurally parse')
        slot, text = slot_zero(payload, budget)
        if image == VIOLET and (sha256(payload).hexdigest() != PAYLOAD_SHA or slot_topology(payload, budget)['classification']
                               != old_shape['root_slot_0']['classification']):
            raise ValueError('The exact prior donor slot interpretation changed')
        refs = exact_refs(image, stamp[0], path, shape, budget)
        if source_stamp(image) != stamp:
            raise ValueError('An original source archive changed')
        strings.append(text)
        results.append({'decoded_size': len(payload), 'root': shape['root'], 'slot_0': slot,
                        'bounded_rooted_resource_links': refs, 'one_existing_owner_bytes_opened': span[1]})
    mother, naveen = results
    print(json.dumps({'mother': mother, 'naveen': naveen,
                      'same_root_slot_layout': mother['root'] == naveen['root'],
                      'same_slot_0_target_shape': mother['slot_0'] == naveen['slot_0'],
                      'slot_0_string_equal_if_both_strings': strings[0] == strings[1] if None not in strings else None,
                      'original_donor_rig_and_clip_binding_verified': False, 'clip_payloads_opened': 0,
                      'staged_files': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
