"""Check two Hotel Z child-scene variants and one room model family."""

import json
from pathlib import PurePosixPath
from time import monotonic

from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_field_members import receipt, scene_shape
from za_native_hotel_subscenes import PARENT, PARENT_SHA
from za_native_scene_delivery import HOTEL_PACK, HOTEL_PACK_LIMIT, logical_file
from za_native_station_asset_identity import archive_reads, member_coverage, pack_was_read
from za_native_trace_packs import INPUT, PRIVATE


CHILD_REPORT = 'paldea-unified-za-supplied-hotel-subscenes-01'
TRACE_REPORT = 'paldea-unified-za-supplied-hotel-trace-01'
ROOM = 'field/model/t1/t1_i/t1_i001/t1_i001'
CHILD_FAMILIES = ('t1_i001_map_change_gimmick', 't1_i001_placement_npc_spawner')
BUFFER_PACK = 'arc/fieldmodelt1t1_it1_i001t1_i001.trmbf.trpak'
MODEL_PACK = 'arc/fieldmodelt1t1_it1_i001t1_i001.trmdl.trpak'
MODEL_PACK_LIMIT = 256 * 1024
SCENE_SIZE_LIMIT = 64 * 1024


def candidate_paths(previous):
    if (previous['parent'] != PARENT or previous['parent_sha256'] != PARENT_SHA
            or not previous['catalogue_lookup_performed'] or previous['normalized_candidate_count'] != 2):
        raise ValueError('Expected the exact Hotel Z parent pointer report')
    rows = []
    for stem, node in zip(CHILD_FAMILIES, previous['nodes'], strict=True):
        field, = node['fields']
        logical = logical_file(field['normalized_child'])
        if (field['slot'] != 0 or not field['contains_parent_segments'] or field['literal_suffix'] != '.trscn'
                or PurePosixPath(logical).name != f'{stem}.trscn'
                or not any(row['logical_path'] == logical and row['directory_rows'] == 0 for row in previous['children'])):
            raise ValueError('Expected the verified unnumbered child witness absent from the catalogue')
        for number in (0, 1):
            rows.append({'role': 'numbered_child_scene', 'source_witness': logical,
                         'logical_path': logical_file(f'{logical[:-6]}_{number}.trscn')})
    rows.extend({'role': role, 'source_witness': BUFFER_PACK, 'logical_path': f'{ROOM}{suffix}'}
                for role, suffix in (('room_model', '.trmdl'), ('room_model_buffer', '.trmbf'),
                                     ('room_collision_hint', '_col.trcol')))
    return rows


def member_row(archive, row, pack, entry_reads, exterior_reads, budget):
    role, logical = row['role'], row['logical_path']
    allowed = {HOTEL_PACK: HOTEL_PACK_LIMIT} if role == 'numbered_child_scene' else {MODEL_PACK: MODEL_PACK_LIMIT}
    interval = archive.packs.get(fnv(pack))
    row['owner_pack_archive_overlap_on_entry'] = pack_was_read(interval, entry_reads)
    row['owner_pack_archive_overlap_outside'] = pack_was_read(interval, exterior_reads)
    if (pack not in allowed or interval is None or not 0 < interval[1] <= allowed[pack]
            or not row['owner_pack_archive_overlap_on_entry']):
        return
    key = fnv(logical)
    member, _ = archive.member(pack, key, decode=False)
    if member is None:
        raise ValueError('Catalogue claim did not match an exact archive pack member')
    row['pack_member'] = member
    row['complete_encoded_member_read_on_entry'] = member_coverage(archive, pack, logical, entry_reads)
    row['complete_encoded_member_read_outside'] = member_coverage(archive, pack, logical, exterior_reads)
    if role == 'numbered_child_scene' and 0 < member['decoded_size_declared'] <= SCENE_SIZE_LIMIT:
        member, data = archive.member(pack, key, decode=True)
        if data is not None:
            row['pack_member'] = member
            try:
                row['scene_shape'] = scene_shape(data, budget)
            except ValueError:
                budget.check()
                row['scene_envelope_parsed'] = False


def main():
    rows = candidate_paths(receipt(PRIVATE / 'runs' / CHILD_REPORT / 'child.log'))
    trace = receipt(PRIVATE / 'runs' / TRACE_REPORT / 'child.log')
    observed = {row['private_pack']: row for row in trace['world_candidates'] if row['exact_start_reads'] > 0}
    if trace['arrival_only_world_packs'] != 5 or not {HOTEL_PACK, BUFFER_PACK} <= observed.keys():
        raise ValueError('Expected the exact Hotel Z entry-versus-exterior trace')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 10
    keys = {fnv(row['logical_path']): row for row in rows}
    if len(keys) != len(rows):
        raise ValueError('Hotel Z candidate hash collision')
    owners = archive_members(image, stamp[0], keys, budget)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        entry_reads = archive_reads('supplied-hotel-enter-01', archive.end - archive.start)
        exterior_reads = archive_reads('supplied-hotel-travel-01', archive.end - archive.start)
        for key, row in keys.items():
            matching = owners[key]
            row.update(member_hash=f'{key:016x}', matching_directory_rows=len(matching),
                       unique_owner=matching[0] if len(matching) == 1 else None)
            pack = row['unique_owner']
            row['owner_observed_entry_only_world_read'] = observed.get(pack)
            if pack is not None:
                member_row(archive, row, pack, entry_reads, exterior_reads, budget)
        payload_bytes = archive.total_read
    if source_stamp(image) != stamp:
        raise ValueError('Staged Z-A ROMFS changed during inspection')
    print(json.dumps({'candidate_rows': rows, 'pack_payload_bytes_read': payload_bytes,
                      'loose_path_requests_verified': False, 'visual_activation_verified': False,
                      'host_scene_writes': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
