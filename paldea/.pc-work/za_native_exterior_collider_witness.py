"""Resolve finite exterior collider name witnesses using archive metadata only."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_native_scene_delivery import QA
from za_native_station_asset_identity import (
    EXTERIOR_BASELINE, EXTERIOR_CONTROL, EXTERIOR_FAMILIES, archive_reads, covered_member, live_candidates, receipt,
)
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index
from violet_scene_dependencies import _Budget, archive_members, fnv
from violet_scene_stage import source_stamp


PLACEMENT_REPORT = 'paldea-unified-za-field-placement-02'
IDENTITY_RUN = 'exterior-asset-identity-01'
# The chrcol role is spelled _chrcol_col.trcol in the native placement witnesses.
SUFFIXES = ('_col', '_chrcol_col', '_hicol_col', '_allchrcol_col')


def native_spellings():
    report = receipt(PRIVATE / 'runs' / PLACEMENT_REPORT / 'child.log')
    if not report['source_unchanged'] or report['identity_mode'] != 'exact_member_keys':
        raise ValueError('Expected the archived exact native placement receipt')
    names = {item['literal_path'] for row in report['members'] if row['exact_source_owner_verified']
             for item in row.get('catalogue_verified_resource_strings', ())}
    if any(not any(path.endswith(suffix + '.trcol') for path in names) for suffix in SUFFIXES):
        raise ValueError('A candidate suffix lacks an archived native witness')
    return names


def families():
    for family in live_candidates(EXTERIOR_FAMILIES):
        stem = family['model'].removesuffix('.trmdl')
        yield family, [(suffix, stem + suffix + '.trcol') for suffix in SUFFIXES]


def interval_evidence(interval, reads):
    offset, width = interval
    overlaps = [(ordinal, millis) for ordinal, start, stop, millis in reads
                if offset < stop and start < offset + width]
    return {'observed': bool(overlaps), 'first_ordinal': overlaps[0][0] if overlaps else None,
            'first_ms': overlaps[0][1] if overlaps else None, 'range_read_count': len(overlaps),
            'entire_owner_interval_covered': bool(covered_member(reads, offset, width))}


def ranking(row):
    ordinary = row['variant'] == '_col'
    return (not row['held_owner_reads']['observed'], row['model_loose_request_observed'],
            row['exterior_owner_reads']['entire_owner_interval_covered'], ordinary, row['same_owner_as_model'])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9-]{1,24}', args.label):
        raise ValueError('Expected a short private report label')
    output = PRIVATE / f'za-exterior-collider-witness-{args.label}.json'
    if output.parent.resolve() != output.parent or output.exists():
        raise ValueError('Expected fresh direct D: report path')
    native_spellings()
    control = receipt(QA / IDENTITY_RUN / 'station-asset-read-report.json')
    if control['kind'] != 'za_station_asset_identity_runtime' or control['run'] != IDENTITY_RUN:
        raise ValueError('Expected the admitted exterior model-only report')
    model_requests = {row['logical_path'] for row in control['files'] if row['exact_requested']}
    inputs = receipt(INPUT / 'input-receipt.json')
    if not all(inputs[key] for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected currently verified staged inputs')

    source = INPUT / 'za/romfs.bin'
    before = source_stamp(source)
    targets = list(families())
    keys = {fnv(path) for family, colliders in targets for path in (family['model'], *(p for _, p in colliders))}
    if len(keys) != 10:
        raise ValueError('Unexpected ambiguous candidate path hashes')
    budget = _Budget()
    budget.deadline = monotonic() + 12
    owners = archive_members(source, before[0], keys, budget)
    starts, names, archive_size, _ = load_archive_index(source)
    intervals = {name: (offset, starts[i + 1] - offset) for i, (offset, name) in enumerate(zip(starts, names)) if name}
    route = archive_reads(EXTERIOR_BASELINE, archive_size)
    held = archive_reads(EXTERIOR_CONTROL, archive_size)
    choices = []
    rows = []
    for family, colliders in targets:
        model = family['model']
        model_pack = family['pack']
        model_owner_verified = owners[fnv(model)] == [model_pack]
        for suffix, path in colliders:
            found = owners[fnv(path)]
            owner = found[0] if len(found) == 1 else None
            interval = intervals.get(owner)
            row = {'model_path': model, 'model_owner_verified': model_owner_verified,
                   'model_loose_request_observed': model in model_requests, 'collider_path': path,
                   'member_hash': f'{fnv(path):016x}', 'variant': suffix, 'owner_count': len(found),
                   'unique_catalogue_owner_pack': owner, 'same_owner_as_model': model_owner_verified and owner == model_pack,
                   'typed_model_collision_link_verified': False, 'collider_loose_request_verified': False}
            if interval:
                row.update(owner_archive_offset=hex(interval[0]), owner_archive_bytes=interval[1],
                           exterior_owner_reads=interval_evidence(interval, route),
                           held_owner_reads=interval_evidence(interval, held))
                if model_owner_verified and row['exterior_owner_reads']['observed']:
                    choices.append(row)
            rows.append(row)
    if before != source_stamp(source):
        raise ValueError('Staged input changed while reading catalogue metadata')
    leading = max(choices, key=ranking) if choices else None
    result = {'phase_baseline': EXTERIOR_BASELINE, 'held_control': EXTERIOR_CONTROL,
              'exact_catalogue_colliders': rows, 'best_next_candidate': leading,
              'member_payloads_read': 0, 'source_romfs_unchanged': True,
              'typed_model_collision_link_verified': False, 'visibility_verified': False}
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'report': output.name, 'candidates_checked': len(rows),
                      'next_candidate_found': leading is not None}), flush=True)


if __name__ == '__main__':
    main()
