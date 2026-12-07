"""Check retained stock Wild Zone routes for delivery of Scatterbug's exact base parameter owner."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_enrollment_attribution import json_input, require
from violet_scene_stage import source_stamp
from za_compass_restored_wild_parameter_packs import PACKS, STOCK_SPAN
from za_compass_stock_form_parameter_analogue import pack_name
from za_native_fletchling_parameter_delivery import CONTROLS_BY_RUN, LOCK, THROW, delivery
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import WORK, bounded_bytes, load_control
from za_native_station_third_consent_trace import archive_ranges
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index, trace_rows
from za_native_wild_entry_trace import CONTROLS, ENTRY, EXTRA_INPUT, HOLD


ROUTE_JOB = 'paldea-za-compass-stock-form-spawner-route-01'
ROUTE_SHA = 'ec5da9242a721a306c67d325bee4f89ec92cdbe18fdae098c21945e929c1e996'
TRACE_CAP = 512 << 10


def stock_trace(run, control_sha, trace_sha, expected_count=None):
    control, fingerprint = load_control(WORK / f'unified-za-{run}.json')
    label = f'paldea-unified-za-{run}'
    lease = json_input(PRIVATE / 'runs' / label / 'profile.json')
    original = json_input(QA / run / 'receipt.json')
    raw = bounded_bytes(QA / run / 'romfs-reads.log', TRACE_CAP)
    require(fingerprint == control_sha and control['label'] == run and control['trace_reads'] is True
            and (lease['label'], lease['exit_code'], lease['status']) == (label, 0, 'passed')
            and lease['all_children_exited'] is True and lease['lease_released'] is True
            and original['source_romfs_unchanged'] is True and original['known_host_and_game_library'] is True
            and original['global_input_or_desktop_switch'] is False and sha256(raw).hexdigest() == trace_sha,
            'compass_scatterbug_stock_trace_authority_changed')
    rows = list(trace_rows(BytesIO(raw)))
    require(expected_count is None or len(rows) == expected_count, 'compass_scatterbug_read_trace_row_count_changed')
    return control, archive_ranges(rows)


def exact_spans(starts, names):
    require(len(starts) == len(names) + 1, 'compass_scatterbug_directory_extent_changed')
    base, exact = pack_name(664, 0), pack_name(664, 6)
    fletchling = PACKS['stock_fletchling']
    matched = {}
    for i, name in enumerate(names):
        if name in (base, exact, fletchling):
            require(name not in matched and starts[i] < starts[i + 1], 'compass_scatterbug_ambiguous_directory_owner')
            matched[name] = (starts[i], starts[i + 1] - starts[i])
    require(matched.get(fletchling) == STOCK_SPAN and base in matched and exact not in matched,
            'compass_scatterbug_directory_control_changed')
    return matched[base]


def observations(traces, base_span):
    for replay in (LOCK, THROW):
        require(delivery(traces[replay], STOCK_SPAN, {})['whole_request_ordinals'] == [1570],
                'compass_scatterbug_fletchling_whole_read_control_changed')
    return {label: {name: value for name, value in delivery(rows, base_span, {}).items()
                    if name != 'whole_reads_before_reviewed_capture'} for label, rows in traces.items()}


def main():
    started = monotonic()
    proof = released_report(ROUTE_JOB, ROUTE_SHA)
    route = proof['selected_original_route']
    require(proof['species_form'] == [664, 6] and route['appearance_object_name'] == 'spn_outzone_a0201_950'
            and route['transform_row_index'] == [8, 52] and route['target_is_only_positive_link'] is True
            and proof['source_declared_holder_area_token'] == 't1'
            and proof['runtime_parameter_selection_verified'] is False,
            'compass_scatterbug_exact_stock_route_changed')
    runs = {label: stock_trace(label, *CONTROLS[label][:2]) for label in (HOLD, ENTRY)}
    for label in (LOCK, THROW):
        control, _, trace, count, _ = CONTROLS_BY_RUN[label]
        runs[label] = stock_trace(label, control, trace, count)
    require(runs[ENTRY][0]['input'] == runs[HOLD][0]['input'] + EXTRA_INPUT
            and runs[THROW][0]['input'] == runs[LOCK][0]['input'] + ',3478:ZR:24',
            'compass_scatterbug_stock_hold_entry_or_aim_throw_sequence_changed')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    base_span = exact_spans(starts, names)
    traces = {label: rows for label, (_, rows) in runs.items()}
    require(all(0 <= at < end <= size for rows in traces.values() for _, at, end, _ in rows),
            'compass_scatterbug_retained_trace_exceeds_archive')
    result = observations(traces, base_span)
    require(source_stamp(image) == stamp and monotonic() - started < 0.85,
            'compass_scatterbug_retained_trace_source_or_time_bound')
    print(json.dumps({'kind': 'za_compass_stock_scatterbug_parameter_trace', 'source_route_receipt_sha256': ROUTE_SHA,
                      'exact_base_pack_name': pack_name(664, 0), 'exact_base_pack_span': base_span,
                      'exact_664_06_pack_spelling_indexed': False, 'retained_stock_base_owner_reads': result,
                      'original_base_parameter_pack_payload_bytes_read': 0,
                      'live_spawner_or_form_attribution_and_parameter_selection_verified': False},
                     allow_nan=False), flush=True)


def self_test():
    start, width = STOCK_SPAN
    base = (42, 16)
    assert exact_spans([42, 58, start, start + width], [pack_name(664, 0), None, PACKS['stock_fletchling']]) == base
    control = [(1570, start, start + width, 40)]
    traces = {HOLD: [(3, 42, 48, 20)], ENTRY: [(3, 42, 58, 25)], LOCK: control, THROW: control}
    assert observations(traces, base) == {HOLD: {'whole_request_ordinals': [], 'any_overlap_count': 1},
                                        ENTRY: {'whole_request_ordinals': [3], 'any_overlap_count': 1},
                                        LOCK: {'whole_request_ordinals': [], 'any_overlap_count': 0},
                                        THROW: {'whole_request_ordinals': [], 'any_overlap_count': 0}}
    print('Synthetic exact pack span, whole read, partial read and retained transport controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
