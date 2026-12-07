"""Find exact Z-A Wild Zone resource leads before the retained gate entry."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import re

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_instance_owner_inventory import pinned
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_FRAME_BYTES, WORK, bounded_bytes, load_control
from za_native_station_threshold_trace import attribute, difference
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, load_archive_index, trace_rows
from za_native_wild_entry_trace import ENTRY, HOLD, read_history


MAP, TRAVEL = 'stock-wild-map-01', 'stock-wild-travel-01'
ARCHIVE = PACK_ARCHIVE.encode('ascii')
NAV = {
    MAP: ('d2dad482484d95b18ef89431bb4ad76cfff7198609d04125d013a929bdd8049a',
          'e91b5cfeb2522e4ab649ebf9e5bcac58cb6676a5fe6fa77146a489bcee114b53',
          {2860: '77ab2fae7582a55d8f3558572f29876de9a257b3c5859d91004b7f7a8380ecd5'}),
    TRAVEL: ('0bdafd7ba8c2a56dde14231d19f102303649b7a466ac58005df23e4f27d32703',
             '83c284ff7ef983de04641ae55a3dcbe998f43ec6382b552a4dca6c670d213a46',
             {2920: '812d219607b1b0471c9d2a2e18711e2015cbf6fa4240e05e90e6c7a9f4e205ff',
              3200: 'd0fcac2e240969f206abc9c0a9ad7af15e8a05b513cdfc0ee925e8fbb5b0d15f',
              3510: 'a1e3c0bf35ed51993093fd1705e7ddc3efbc93e8a8f31e9a96f32797b0f8b545',
              4250: '2c147b1d1032279cb83c672334569b4ebb575fa037ac19ff5736500bd2bcdf28'}),
}
ROSTER_CUT, YES_CUT, GATE_CUT = 56_990, 62_211, 75_153
ROSTER_ORDINALS = tuple(range(1704, 1711))
ROSTER_JOB = 'paldea-unified-za-stock-wild-roster-trace-01'
ROSTER_REPORT_SHA = 'a155ea72b6624c7942312b0c868615441707dc2c5fd6726f8286a5bd6fbbacee'
ARRIVAL_COUNT = 104
GEOMETRY = 'arc/fieldmodelt1t1_wildzonet1_veil_wildzone_01t1_veil_wildzone_01_col.trcol.trpak'
GEOMETRY_SPAN = (4_061_073_072, 6544)
DATA_PREFIX = ('arc/worldik_data', 'arc/worldik_scenefield', 'arc/worldik_obj_templatefield', 'arc/worldik_script')
SCHEDULE = re.compile(r'wild_?zone|encount|object_generation_range|(?:poke(?:mon)?|wild)[_-]?(?:placement|generation|generator|spawner|spawn|schedule|lottery)|(?:placement|spawner)[_-]?(?:wild|poke(?:mon)?)')
RECORD_FORMS = ('.bin.trpak', '.trscn.trpak', '.trins.trpak', '.trsot.trpak', '.trtbl.trpak', '.imap.trpak')
MAX_CANDIDATES = 12


def read_navigation(label):
    control_sha, trace_sha, frames = NAV[label]
    control, digest = load_control(WORK / f'unified-za-{label}.json')
    run = QA / label
    qa = receipt(run / 'receipt.json')
    job_label = f'paldea-unified-za-{label}'
    job = receipt(PRIVATE / 'runs' / job_label / 'profile.json')
    raw = bounded_bytes(run / 'romfs-reads.log', 128 * 1024)
    if (digest != control_sha or control['label'] != label or sha256(raw).hexdigest() != trace_sha
            or (job['label'], job['status'], job['exit_code']) != (job_label, 'passed', 0)
            or not all(job[key] is True for key in ('all_children_exited', 'lease_released'))
            or not all(qa[key] is True for key in ('game_render_series_complete', 'known_host_and_game_library',
                'supplied_seed_verified', 'source_romfs_unchanged', 'staged_romfs_mounted'))
            or qa['global_input_or_desktop_switch'] is not False):
        raise ValueError('Expected the original matched stock map and fast-travel provenance')
    for frame, expected in frames.items():
        png = bounded_bytes(run / f'data/build/frames/frame_{frame:05}.png', MAX_FRAME_BYTES)
        if frame not in control['capture_frames'] or sha256(png).hexdigest() != expected:
            raise ValueError('The exact stock menu, roster or gate image changed')
    return control, list(trace_rows(BytesIO(raw)))


def compared(nav, travel):
    new, _ = difference(travel, nav)
    reverse, _ = difference(nav, travel)
    roster = [row for row in new if row[3] <= ROSTER_CUT]
    if (len(new) != 111 or reverse or tuple(row[0] for row in roster) != ROSTER_ORDINALS
            or any(ROSTER_CUT < row[3] <= YES_CUT for row in new)):
        raise ValueError('Expected the exact seven pre-confirmation roster reads and 104 travel reads')
    return roster, new[len(roster):]


def whole_ranges(rows):
    result = {}
    for ordinal, (path, start, width, millis) in enumerate(rows, 1):
        if path == ARCHIVE and width:
            result.setdefault((start, width), (ordinal, millis))
    return result


def schedule_role(name):
    if name.startswith(DATA_PREFIX) and name.endswith(RECORD_FORMS) and SCHEDULE.search(name):
        return 'world_spawn_or_zone_record_name'
    return None


def field_pack_role(name):
    if name.startswith('arc/worldik_scenefield'):
        if name.endswith('.trscn.trpak'):
            return 'field_scene_pack_name'
        if name.endswith('.trins.trpak'):
            return 'field_instance_pack_name'
    if name.startswith('arc/worldik_') and name.endswith('.trwld.trpak'):
        return 'world_pack_name'
    if (name.startswith('arc/fieldmodel') and name.endswith('.trcol.trpak')
            and ('ground' in name or 'terrain' in name)):
        return 'ground_collision_pack_name'
    return None


def require_field_arrival_inputs(arrivals, traces):
    if (len(arrivals) != ARRIVAL_COUNT or any(not YES_CUT < millis <= GATE_CUT
            or (start, stop - start) not in traces[ENTRY] for _, start, stop, millis in arrivals)):
        raise ValueError('Expected the exact 104 gate-arrival keys repeated in the reviewed target trace')
    prior = pinned(PRIVATE / 'runs' / ROSTER_JOB / 'child.log', ROSTER_REPORT_SHA)
    if (prior['reviewed_gate_frame'] != 4250 or prior['later_travel_only_range_count'] != ARRIVAL_COUNT
            or prior['pack_payloads_read'] != 0
            or any(prior['preloaded_geometry_control_whole_reads'][label] != list(trace[GEOMETRY_SPAN])
                   for label, trace in traces.items())):
        raise ValueError('The sealed roster evidence or preloaded veil control changed')


def field_arrival_results(starts, names, intervals, arrivals, held, traces):
    candidates = []
    for row in attribute(starts, names, arrivals, held):
        matches = row['named_overlaps']
        if row['interval_attribution_truncated'] or len(matches) != 1:
            continue
        match, = matches
        name = match['pack']
        span = row['offset'], row['bytes_requested']
        role = field_pack_role(name)
        if name == GEOMETRY or role is None or intervals[name] != span:
            continue
        candidates.append({'owner': name, 'role_by_catalogue_name': role,
                           'archive_offset': span[0], 'indexed_bytes': span[1],
                           'arrival_ordinal_and_ms': traces[TRAVEL][span],
                           'target_ordinal_and_ms': traces[ENTRY][span],
                           'map_hold_any_overlap': match['pack_interval_also_read_in_no_prompt']})
    negative = {'owner': GEOMETRY, 'archive_offset': GEOMETRY_SPAN[0], 'indexed_bytes': GEOMETRY_SPAN[1],
                'map_hold_ordinal_and_ms': traces[MAP][GEOMETRY_SPAN],
                'arrival_ordinal_and_ms': traces[TRAVEL][GEOMETRY_SPAN],
                'target_ordinal_and_ms': traces[ENTRY][GEOMETRY_SPAN]}
    return {'whole_named_field_arrival_rows': candidates, 'preloaded_veil_negative': negative}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--field-arrival', action='store_true')
    args = parser.parse_args()
    map_control, nav = read_navigation(MAP)
    travel_control, travel = read_navigation(TRAVEL)
    hold_control, hold = read_history(HOLD)
    enter_control, enter = read_history(ENTRY)
    controls = (map_control, travel_control, hold_control, enter_control)
    if ({c['supplied_save_seed'] for c in controls} != {'lumiose-open-01'}
            or hold_control['input'] != travel_control['input'] + ',4680:STICK_UP:100'
            or not enter_control['input'].startswith(hold_control['input'] + ',5000:A:10,')):
        raise ValueError('Expected the same seed and actual sequence continuing through the gate')
    roster, arrivals = compared(nav, travel)
    traces = {label: whole_ranges(rows) for label, rows in ((MAP, nav), (TRAVEL, travel), (HOLD, hold), (ENTRY, enter))}
    if args.field_arrival:
        require_field_arrival_inputs(arrivals, traces)
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the current direct staged stock archive')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    intervals = {name: (starts[i], starts[i + 1] - starts[i]) for i, name in enumerate(names) if name}
    if intervals.get(GEOMETRY) != GEOMETRY_SPAN or any(GEOMETRY_SPAN not in trace for trace in traces.values()):
        raise ValueError('The independent fully read preloaded Wild Zone geometry control changed')
    held = [(i, at, at + width, ms) for i, (path, at, width, ms) in enumerate(nav, 1) if path == ARCHIVE and width]
    if any(end > size for _, _, end, _ in held + roster + arrivals):
        raise ValueError('The historical read was outside the staged archive')
    if args.field_arrival:
        result = field_arrival_results(starts, names, intervals, arrivals, held, traces)
        if source_stamp(image) != stamp:
            raise ValueError('The stock source changed during directory-only lookup')
        print(json.dumps(result, indent=2), flush=True)
        return
    roster_result = []
    for row in attribute(starts, names, roster, held):
        matches = row['named_overlaps']
        owner = None
        if len(matches) == 1 and not row['interval_attribution_truncated'] and matches[0]['read_fully_within_pack']:
            name = matches[0]['pack']
            if intervals[name] == (row['offset'], row['bytes_requested']):
                owner = name
        roster_result.append({'ordinal': row['ordinal'], 'ms': row['first_read_ms'], 'complete_exact_owner': owner})
    candidates = []
    for name, span in intervals.items():
        if not schedule_role(name):
            continue
        observed = {label: trace[span] for label, trace in traces.items() if span in trace}
        if TRAVEL in observed and observed[TRAVEL][1] <= GATE_CUT and HOLD in observed and ENTRY in observed:
            candidates.append({'owner': name, 'indexed_bytes': span[1], 'archive_offset': span[0],
                               'whole_requests_by_run_ordinal_and_ms': observed,
                               'also_whole_in_map_without_selected_zone': MAP in observed})
    candidates.sort(key=lambda row: (row['also_whole_in_map_without_selected_zone'], row['indexed_bytes'], row['owner']))
    if source_stamp(image) != stamp:
        raise ValueError('The stock source changed during directory-only lookup')
    print(json.dumps({'reviewed_roster_frame': 3200, 'reviewed_gate_frame': 4250,
                      'roster_phase_exact_ranges': roster_result, 'later_travel_only_range_count': len(arrivals),
                      'shared_pre_gate_world_record_candidate_count': len(candidates),
                      'bounded_candidates': candidates[:MAX_CANDIDATES],
                      'preloaded_geometry_control_whole_reads': {label: trace[GEOMETRY_SPAN] for label, trace in traces.items()},
                      'pack_payloads_read': 0, 'storage_clock_aligned_to_presents': False,
                      'live_species_identity_or_spawn_schedule_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
