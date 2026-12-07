"""Compare exact private Violet and Z-A collision member metadata without emitting geometry."""
import json
from pathlib import Path, PurePosixPath
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_dependencies import Archive, DATA, MAX_BYTES, _Budget, _Reader, archive_members, fnv, literal_paths
from violet_scene_stage import asset_path, decoded_entry, source_stamp
from za_native_trace_packs import PRIVATE


STATION = PRIVATE / 'runs/paldea-unified-za-field-placement-02/child.log'
STATION_COLLISION_LEAVES = ('t1_b_passage_gate_col.trcol', 't1_b_passage_c_col.trcol')


def native_entries(image, size, archive, budget):
    if STATION.resolve(strict=True) != STATION or not 0 < STATION.stat().st_size <= 128 * 1024:
        raise ValueError('station_placement_receipt_out_of_bounds')
    placement = json.loads(STATION.read_text(encoding='utf-8'))
    if not placement['source_unchanged'] or placement['exact_start_field_reads'] < 1:
        raise ValueError('missing_observed_station_placement_receipt')
    candidates = {leaf: set() for leaf in STATION_COLLISION_LEAVES}
    for member in placement['members']:
        for witness in member.get('catalogue_verified_resource_strings', ()):
            path = witness['literal_path']
            leaf = PurePosixPath(path).name
            if leaf in candidates:
                candidates[leaf].add((asset_path(path), witness['catalogue_owner_pack']))
    exact = [next(iter(rows)) for rows in candidates.values() if len(rows) == 1]
    owners = archive_members(image, size, {fnv(path) for path, _ in exact}, budget)
    selected = []
    for path, pack in exact:
        key = fnv(path)
        if owners[key] != [pack]:
            raise ValueError('station_collision_directory_owner_changed')
        metadata, _ = archive.member(pack, key, decode=False)
        if metadata is None:
            raise ValueError('station_collision_member_missing')
        if not 0 < metadata['decoded_size_declared'] <= MAX_BYTES or metadata['encoding'] == 'unknown':
            continue
        metadata, payload = archive.member(pack, key, decode=True)
        if payload is not None:
            selected.append((dict(metadata, logical_path=path, directory_owner_verified=True,
                                  member_selector='observed_placement_literal_and_canonical_path_hash'),
                             payload))
    if not selected:
        raise ValueError('no_exact_native_collision_samples')
    return selected, len(exact)


def collision_shape(payload, budget):
    first_word = int.from_bytes(payload[:4], 'little')
    header = {'first_word_points_to_aligned_table_range':
              len(payload) >= 8 and 4 <= first_word <= len(payload) - 4 and first_word % 4 == 0,
              'printable_first_four_bytes': len(payload) >= 4 and all(32 <= byte < 127 for byte in payload[:4]),
              'printable_next_four_bytes': len(payload) >= 8 and all(32 <= byte < 127 for byte in payload[4:8])}
    try:
        reader = _Reader(memoryview(payload), budget)
    except ValueError:
        budget.check()
        return {'header': header, 'root_shape': None, 'untyped_root_field_candidates': []}
    root = reader.root
    fields = []
    for slot, offset in enumerate(root.slots):
        if not offset:
            continue
        row = {'slot': slot, 'field_alignment': 8 if (root.at + offset) % 8 == 0 else
               4 if (root.at + offset) % 4 == 0 else 2 if (root.at + offset) % 2 == 0 else 1}
        try:
            pointer = root.pointer(slot, required=True)
        except ValueError:
            budget.check()
            row['forward_offset_candidate'] = False
        else:
            row['forward_offset_candidate'] = True
            try:
                reader.table(pointer)
            except ValueError:
                budget.check()
                row['table_target_candidate'] = False
            else:
                row['table_target_candidate'] = True
            try:
                text = reader.raw_string(pointer)
            except ValueError:
                budget.check()
                row['ascii_string_target_candidate'] = False
            else:
                row['ascii_string_target_candidate'] = text.isascii() and all(32 <= value < 127 for value in text)
        fields.append(row)
    return {'header': header, 'root_shape': {'table_bytes': root.byte_size, 'field_offsets': list(root.slots)},
            'untyped_root_field_candidates': fields}


def external_references(image, size, rows, budget):
    wanted = set()
    for metadata, payload in rows:
        paths = sorted(literal_paths(payload, budget))
        logical = metadata.get('logical_path')
        candidates = {path: {path} for path in paths[:24]}
        if logical:
            folder = PurePosixPath(logical).parent
            for path, choices in candidates.items():
                if '/' not in path:
                    choices.add(str(folder / path))
        metadata.update(external_literal_count=len(paths), external_literal_sample=candidates)
        wanted.update(fnv(path) for choices in candidates.values() for path in choices)
    owners = archive_members(image, size, wanted, budget) if wanted else {}
    for metadata, _ in rows:
        metadata['external_literal_sample'] = {path: sorted(x for x in choices if len(owners[fnv(x)]) == 1)
                                               for path, choices in metadata['external_literal_sample'].items()}


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 16
    receipt = json.loads((DATA / 'violet-scene-dependencies-01.json').read_text(encoding='utf-8'))
    prior, = [entry for entry in receipt['verified_archive_dependencies'] if entry['path'].endswith('.trcol')]
    native_image = DATA / 'za/romfs.bin'
    donor_image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    native_stamp, donor_stamp = source_stamp(native_image), source_stamp(donor_image)
    with donor_image.open('rb') as stream:
        donor_meta, donor_bytes = decoded_entry(Archive(donor_image, stream, budget), prior, prior['path'], prior_digest=True)
    owners = archive_members(donor_image, donor_stamp[0], {fnv(prior['path'])}, budget)
    if owners[fnv(prior['path'])] != [prior['pack']]:
        raise ValueError('donor_collision_directory_owner_mismatch')
    donor_meta.update(logical_path=prior['path'], directory_owner_verified=True,
                      **collision_shape(donor_bytes, budget))
    external_references(donor_image, donor_stamp[0], [(donor_meta, donor_bytes)], budget)
    with native_image.open('rb') as stream:
        native, found = native_entries(native_image, native_stamp[0], Archive(native_image, stream, budget), budget)
    external_references(native_image, native_stamp[0], native, budget)
    for metadata, payload in native:
        metadata.update(collision_shape(payload, budget), same_first_4_as_violet=payload[:4] == donor_bytes[:4],
                        same_first_8_as_violet=payload[:8] == donor_bytes[:8])
        metadata['same_root_shape_as_violet'] = (metadata['root_shape'] is not None
                                                 and metadata['root_shape'] == donor_meta['root_shape'])
    if native_stamp != source_stamp(native_image) or donor_stamp != source_stamp(donor_image):
        raise ValueError('collision_source_changed_during_probe')
    report = {'violet': donor_meta, 'native_za': [metadata for metadata, _ in native],
              'station_placement_literal_candidates': found, 'collision_schema_typed': False,
              'geometry_or_native_install_verified': False, 'sources_unchanged': True}
    with (DATA / 'violet-collision-comparison-01.json').open('x', encoding='utf-8') as output:
        json.dump(report, output, indent=2)
        output.write('\n')
    print(json.dumps({'native_samples': len(native), 'native_samples_with_logical_path':
                      sum(metadata['logical_path'] is not None for metadata, _ in native),
                      'violet_collision_bytes': len(donor_bytes), 'violet_root_shape': donor_meta['root_shape'] is not None,
                      'native_root_shape_matches': sum(metadata['same_root_shape_as_violet'] for metadata, _ in native),
                      'native_header_prefix_matches': sum(metadata['same_first_8_as_violet'] for metadata, _ in native),
                      'violet_external_literal_count': donor_meta['external_literal_count'],
                      'collision_schema_typed': False, 'sources_unchanged': True}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, StopIteration) as error:
        print(json.dumps({'collision_probe_failed': type(error).__name__,
                          'elapsed_limit': str(error) == 'elapsed_limit'}), flush=True)
        raise SystemExit(1) from None
