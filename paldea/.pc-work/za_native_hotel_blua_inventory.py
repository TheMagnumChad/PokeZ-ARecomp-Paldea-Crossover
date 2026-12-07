"""Report archive coverage of the four known Z-A blua pack owners during Hotel entry."""

import json

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_hotel_transition_trace import DOOR_CLASS, PHASE_MS, WINDOW, require_door_control, require_entry_anchor
from za_native_instance_owner_inventory import HOTEL_IN, HOTEL_OUT, LAYOUT_SHA, TRACES, coverage, pinned
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index


DOOR_SHA = '0299807e4d0dec6dbc5c2e37e224ceedd405badb24f62c682ed1451246728cf2'
OWNER_COUNT = 4


def known_count():
    prior = pinned(INPUT / 'world-resource-layout-05.json', LAYOUT_SHA)
    layout = prior['titles']['za']
    if not prior['offline'] or not prior['sources_unchanged'] or layout['packs_by_type']['.blua'] != OWNER_COUNT:
        raise ValueError('The exact prior four-owner script catalogue count changed')
    door = pinned(PRIVATE / 'runs/paldea-unified-za-supplied-hotel-door-control-01/child.log', DOOR_SHA)
    require_door_control(door)
    return layout['archive_pack_count']


def inventory(starts, names, size, expected_count, entered, held):
    if len(names) != expected_count or any(name is None for name in names):
        raise ValueError('The exact named Z-A directory scope changed')
    selected = [(name, starts[i], starts[i + 1]) for i, name in enumerate(names) if name.endswith('.blua.trpak')]
    if len(selected) != OWNER_COUNT or any(stop > size for _, _, stop, _ in entered + held):
        raise ValueError('Expected only the four indexed blua owners and bounded historical reads')
    require_entry_anchor(starts, names, entered, held)
    lower, upper = (PHASE_MS + period for period in WINDOW)
    before = [row for row in entered if row[-1] < lower]
    entry_window = [row for row in entered if lower <= row[-1] <= upper]
    owners = []
    for name, start, stop in selected:
        outdoor = coverage(held, start, stop)
        interior = coverage(entered, start, stop)
        early = coverage(before, start, stop)
        near_entry = coverage(entry_window, start, stop)
        owners.append({'pack': name, 'archive_relative_start': start, 'archive_bytes': stop - start,
                       'outside_control': outdoor, 'room_entry_run': interior, 'entry_run_before_window': early,
                       'entry_window': near_entry,
                       'new_complete_entry_window_coverage': near_entry['complete_contained_coverage']
                       and not (outdoor['overlap_count'] or early['overlap_count'])})
    return {'blua_pack_owners': owners,
            'fully_covered_in_either_stock_run': [row['pack'] for row in owners if any(
                row[phase]['complete_contained_coverage'] for phase in ('outside_control', 'room_entry_run'))],
            'new_complete_entry_window_owners': [row['pack'] for row in owners if row['new_complete_entry_window_coverage']],
            'coarse_window_ms_near_verified_native_room_read': [lower, upper]}


def main():
    count = known_count()
    traces = {run: archive_ranges(history(run, TRACES[run], authored_prefix='unified-za-')[1])
              for run in (HOTEL_IN, HOTEL_OUT)}
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the private staged offline input receipt')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    result = inventory(starts, names, size, count, traces[HOTEL_IN], traces[HOTEL_OUT])
    if source_stamp(image) != before:
        raise ValueError('The original offline source changed')
    print(json.dumps({**result, 'exterior_control': HOTEL_OUT, 'room_control': HOTEL_IN,
                      'known_scene_component_text': DOOR_CLASS, 'pack_payloads_opened': 0,
                      'live_field_script_or_door_dispatch_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
