"""Join exact fountain-stem placement-owner names in the index against sealed arrival reads."""

from hashlib import sha256
import json
import re
import sys

from violet_academy_courtyard_arrival_owners import DIRECT, FLIGHT, REPEAT, SAVE_SUFFIX, checked_flight
from violet_academy_courtyard_resources import (DIRECT_PINS, FOUNTAIN_OWNER, FOUNTAIN_SPAN, REPEAT_PINS,
                                                fountain_arrival, sealed_arrival)
from violet_poco_path_owner_delta import extent, named_owners
from violet_scene_enrollment_attribution import IMAGE, PACK_ARCHIVE, PROBE, STOCK_BUILD_ID, bounded, json_input, require
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


NAME = re.compile(r'arc/[a-z0-9_/]{0,180}objects_un_c01fountain01\.(trins|trscn|trwld)\.trpak')


def matching_owners(starts, names):
    results = [(name, starts[i], starts[i + 1], match[1])
               for i, name in enumerate(names) if name is not None and (match := NAME.fullmatch(name))]
    require(len(results) <= 8 and len({row[0] for row in results}) == len(results),
            'courtyard_fountain_exact_stem_owner_limit_or_duplicate')
    return results


def main():
    previous = sealed_arrival()
    positive = fountain_arrival(previous)
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True),
            'courtyard_fountain_placement_exact_stock_probe_changed')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    index_digest = sha256(index).hexdigest()
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    candidates = matching_owners(starts, names)
    evidence = {}
    start, size = FOUNTAIN_SPAN
    for key, label, pins, script in (('direct', DIRECT, DIRECT_PINS, FLIGHT), ('repeat', REPEAT, REPEAT_PINS, FLIGHT + SAVE_SUFFIX)):
        receipt, rows, cuts = checked_flight(label, pins, script, probe)
        require(receipt['bound_sha256']['source_romfs_index'] == index_digest
                and receipt['archive_trace']['trace_sha256'] == previous['trace_sha256'][key]
                and list(cuts) == previous['coarse_yes_to_arrival_ms'][key], 'courtyard_fountain_placement_exact_arrival_receipt_changed')
        observed, _ = named_owners(rows, starts, names, width, cuts[-1])
        witness = observed[(FOUNTAIN_OWNER, start, start + size)]
        require(extent(witness, start, start + size) == positive[key], 'courtyard_fountain_placement_exact_positive_model_owner_changed')
        evidence[key] = observed, cuts[0]

    reports = []
    for name, start, stop, suffix in candidates:
        read = {}
        for key, (owners, lower) in evidence.items():
            rows = owners.get((name, start, stop), [])
            seen = extent(rows, start, stop) if rows else None
            read[key] = {'coverage': seen, 'first_seen_before_or_at_fly_hold': seen['first_observer_ms'] <= lower if seen else None,
                         'full_by_reviewed_arrival': bool(seen) and seen['indexed_prefix_read_bytes'] == stop - start}
        reports.append({'owner': name, 'suffix': suffix, 'archive_interval_start': start, 'archive_interval_bytes': stop - start,
                        'reads_through_reviewed_arrival': read, 'fully_read_in_both': all(row['full_by_reviewed_arrival'] for row in read.values())})
    require(source_stamp(IMAGE) == before, 'courtyard_fountain_placement_original_romfs_changed')
    print(json.dumps({'kind': 'violet_academy_fountain_exact_stem_placement_owner_join', 'catalogue_candidates': reports,
                      'full_owners_in_both': sum(row['fully_read_in_both'] for row in reports),
                      'fountain_model_positive_control_in_both': True, 'pack_payloads_opened': 0,
                      'typed_model_reference_verified': False, 'world_placement_verified': False}, allow_nan=False), flush=True)


def self_test():
    names = ('arc/worldsceneobjects_un_c01fountain01.trins.trpak',
             'arc/worldsceneobjects_un_c01fountain01_alt.trscn.trpak', None,
             'arc/worldmapobjects_un_c01fountain01.trwld.trpak', FOUNTAIN_OWNER)
    assert matching_owners(range(len(names) + 1), names) == [(names[0], 0, 1, 'trins'), (names[3], 3, 4, 'trwld')]


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            self_test()
        else:
            require(not sys.argv[1:], 'courtyard_fountain_placement_no_arguments_expected')
            main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_fountain_placement_join_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
