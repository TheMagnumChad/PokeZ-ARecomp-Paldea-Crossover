"""Inspect one exact repeated Violet terrain owner and its bounded root metadata."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import PurePosixPath
import re
from time import monotonic

from violet_poco_path_owner_delta import MAP, read_control
from violet_retained_field_owners import (IMAGE, PACK_ARCHIVE, PRIVATE, RUN, TRACE_CAP, TRACE_SHA, bounded,
                                          fingerprints, require, trace_rows)
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv, literal_paths
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_pose import pointer_view, storage_widths


OWNER = 'arc/field_graphicterrainterrain_00_00ter_00_00.trtrr.trpak'
COMPARATOR = 'arc/field_graphicterrainterrain_00_01ter_00_01.trtrr.trpak'
ROOT = 'field_graphic/terrain/terrain_00_00/ter_00_00.trtrr'
OTHER_ROOT = 'field_graphic/terrain/terrain_00_01/ter_00_01.trtrr'
SPAN = (1486822496, 8640)
DELTA_SHA = '21a18cfea752c741afed506d6d8eabbed905adae7c896f39d8338f378e470cc3'
DELTA = 'paldea-violet-poco-path-owner-delta-01'
ROOT_LIMIT, TABLE_LIMIT, NAME_LIMIT = 256 * 1024, 8, 8
RESOURCE = re.compile(r'(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.(?:trtrr|trterrain|trcol|trmdl|trmsh|trmbf|trwld|trscn)')
PHYSICAL = {'.trmdl', '.trcol', '.trmsh', '.trmbf', '.trtrr', '.trterrain'}


def flatten(logical):
    return 'arc/' + logical.replace('/', '') + '.trpak'


def exact_source():
    raw, _ = bounded(PRIVATE / 'runs' / DELTA / 'child.log', 64 * 1024)
    require(sha256(raw).hexdigest() == DELTA_SHA, 'poco_terrain_admitted_owner_delta_changed')
    delta = json.loads(raw)
    first, next_owner = delta['physical_followup_candidates'][:2]
    require(first == delta['first_physical_owner_for_one_typed_probe']
            and delta['visual_map_label'] == 'Poco Path' and delta['pack_payloads_opened'] == 0
            and (first['owner'], first['archive_interval_start']) == (OWNER, SPAN[0])
            and next_owner['owner'] == COMPARATOR and first['both_runs_complete_indexed_interval'] is True
            and next_owner['both_runs_complete_indexed_interval'] is True
            and [(row['retained']['first_read_ordinal'], row['before_map']['first_read_ordinal'],
                  row['retained']['indexed_interval_bytes'], row['before_map']['indexed_interval_bytes'])
                 for row in (first, next_owner)] == [(316, 316, 8640, 8640), (317, 317, 8640, 8640)]
            and (flatten(ROOT), flatten(OTHER_ROOT)) == (OWNER, COMPARATOR), 'poco_terrain_exact_two_interval_grammar_witness_changed')
    receipt = fingerprints()
    trace, _ = bounded(RUN / 'romfs-reads.log', TRACE_CAP)
    require(sha256(trace).hexdigest() == TRACE_SHA, 'poco_terrain_original_retained_trace_changed')
    before_map, cut = read_control(MAP, receipt)
    outside = list(trace_rows(BytesIO(trace)))
    for rows, field in ((outside, 'retained'), (before_map, 'before_map')):
        subject, at, width, millis = rows[315]
        require(subject == PACK_ARCHIVE.encode('ascii') and (at, width) == SPAN
                and millis == first[field]['first_observer_ms'] <= cut, 'poco_terrain_exact_316th_complete_read_changed')
    return receipt, first, next_owner


def safe_resources(values):
    return sorted({word for word in values if RESOURCE.fullmatch(word)})


def inspect_root(payload, budget):
    try:
        reader = _Reader(memoryview(payload), budget)
    except ValueError:
        budget.check()
        return {'bounded_flatbuffer_root_validated': False, 'root_topology': None, 'rooted_reference_witnesses': [],
                'length_prefixed_resource_candidates': safe_resources(literal_paths(payload, budget))[:NAME_LIMIT]}
    root = reader.root
    require(len(root.slots) <= 32, 'poco_terrain_root_slot_bound')
    fields, references = [], []
    for slot, value in direct_strings(root).items():
        if RESOURCE.fullmatch(value):
            references.append({'slots': [slot], 'direct_length_prefixed_path': value})
    for slot, width in sorted(storage_widths(root).items()):
        kind, pointed = pointer_view(root, slot, width)
        field = {'slot': slot, 'storage_span': width, 'recognized_pointer_shape': kind}
        fields.append(field)
        if kind == 'table' and len(fields) <= TABLE_LIMIT:
            field['direct_child_present_slots'] = list(storage_widths(pointed))
            references.extend({'slots': [slot, child], 'direct_length_prefixed_path': value}
                              for child, value in direct_strings(pointed).items() if RESOURCE.fullmatch(value))
    names = safe_resources(literal_paths(payload, budget))
    require(len(references) <= 32, 'poco_terrain_rooted_reference_bound')
    return {'bounded_flatbuffer_root_validated': True, 'root_topology': fields, 'rooted_reference_witnesses': references,
            'length_prefixed_resource_candidates': names[:NAME_LIMIT], 'embedded_resource_candidate_count': len(names)}


def pack_metadata(archive, reader, members):
    rows = []
    for key, table_at in list(members.items())[:TABLE_LIMIT]:
        row, _ = archive.member(OWNER, key, decode=False)
        table = reader.table(table_at)
        row['resource_strings_from_member_metadata_fields'] = safe_resources(
            value for slot, value in direct_strings(table).items() if slot != 4)[:NAME_LIMIT]
        rows.append(row)
    return rows


def companions(details, metadata):
    stem = ROOT.removesuffix('.trtrr')
    given = {stem + '.trmdl': 'same_stem_candidate', stem + '.trcol': 'same_stem_candidate', stem + '_col.trcol': 'same_stem_candidate'}
    rooted = [row['direct_length_prefixed_path'] for row in details.get('rooted_reference_witnesses', [])]
    embedded = details.get('length_prefixed_resource_candidates', [])
    member_fields = [word for row in metadata for word in row['resource_strings_from_member_metadata_fields']]
    for paths, witness in ((rooted, 'rooted_pointer'), (embedded, 'embedded_resource_candidate'), (member_fields, 'pack_member_metadata_pointer')):
        for path in paths:
            asset = PurePosixPath(path)
            if asset.suffix not in PHYSICAL:
                continue
            if len(asset.parts) == 1:
                canonical = str(PurePosixPath(ROOT).parent / asset)
            elif asset.parts[0] in ('field_graphic', 'world'):
                canonical = path
            else:
                continue
            if canonical != ROOT and (canonical not in given or given[canonical] == 'same_stem_candidate'):
                given[canonical] = witness
    return dict(list(given.items())[:NAME_LIMIT])


def main():
    receipt, observed, next_owner = exact_source()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(IMAGE.resolve(strict=True) == IMAGE and sha256(index).hexdigest() == receipt['bound_sha256']['source_romfs_index'],
            'poco_terrain_native_romfs_index_changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 17
    names = archive_members(IMAGE, stamp[0], [fnv(ROOT), fnv(OTHER_ROOT)], budget)
    proved_root = names[fnv(ROOT)] == [OWNER]
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN
                and archive.packs.get(fnv(COMPARATOR)) == (next_owner['archive_interval_start'], 8640),
                'poco_terrain_original_indexed_intervals_changed')
        _, reader, members = archive.read_pack(OWNER, maximum_width=SPAN[1])
        metadata = pack_metadata(archive, reader, members)
        details, member, refusal = {}, None, 'exact_canonical_path_unconfirmed'
        if proved_root:
            require(fnv(ROOT) in members, 'poco_terrain_directory_member_missing_from_actual_pack')
            member, payload, refusal = read_member(archive, OWNER, fnv(ROOT), ROOT_LIMIT)
            if payload:
                details = inspect_root(payload, budget)
        paths = companions(details, metadata)
        owners = archive_members(IMAGE, stamp[0], [fnv(path) for path in paths], budget)
        dependencies = [{'canonical_candidate': path, 'path_witness': witness,
                         'unique_catalogue_owner': owners[fnv(path)][0] if len(owners[fnv(path)]) == 1 else None,
                         'catalogue_matches': len(owners[fnv(path)])} for path, witness in paths.items()]
        require(archive.total_read == SPAN[1], 'poco_terrain_one_small_owner_pack_read_guard_changed')
    require(source_stamp(IMAGE) == stamp, 'poco_terrain_source_image_changed')
    print(json.dumps({'owner_delta_sha256': DELTA_SHA, 'owner': OWNER, 'original_complete_reads': [observed['retained'], observed['before_map']],
                      'canonical_path_candidate': ROOT, 'canonical_path_unique_owner_verified': proved_root,
                      'comparison_path_candidate': OTHER_ROOT, 'comparison_path_unique_owner_verified': names[fnv(OTHER_ROOT)] == [COMPARATOR],
                      'decoded_terrain_member': member, 'decode_refused_reason': refusal, 'terrain_root_metadata': details,
                      'selected_pack_member_count': len(members), 'bounded_pack_member_metadata': metadata,
                      'model_collision_and_terrain_companion_candidates': dependencies, 'opened_pack_count': 1,
                      'reflected_terrain_field_semantics_verified': False, 'locality_or_player_tile_binding_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'poco_terrain_typed_root_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
