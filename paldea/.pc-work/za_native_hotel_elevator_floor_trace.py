"""Attribute completed stock elevator branch reads to bounded exact owner names."""

import json
import re

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_hotel_elevator_message import OWNER as HOTEL_MESSAGE
from za_native_station_asset_identity import HOTEL_MODEL_OWNER, pack_was_read
from za_native_station_profile_diff import HEX_SHA, WORK, bounded_bytes
from za_native_station_threshold_trace import attribute
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, load_archive_index
from za_native_wild_entry_trace import full_named_requests


HOLD, SECOND, ROOF = 'hotel-elevator-menu-01', 'hotel-elevator-2f-01', 'hotel-elevator-roof-01'
HOLD_PIN = (
    '8d2fddc6b2e92b69ec56ed21def1e0a37c2d096afb7e4b70547cfc2492091eee',
    'c5c86005e885b6896b082ba67922a829e73d0380aa9c8ccdd06ec0360aa8e6cb',
    'd6b4834cdea7fc0d34047a96115ac6e0db53dfbed554fb7b7ba34fe2e1ae590a', 1102,
    {4690: '4a4b39f93f132eaac9e5a57a0379f3a4a5fa8c2aed159f9191a12ae667a45b8f',
     4920: '88f96800e6f37dcfe1147d05b06ce63b86b15887df6217f4b150f0b4e3c43953'},
)
CONTROL_SHA = {
    SECOND: '15079399366b5a9c6b715a12065a687928caea0dccfa4970253ef5eb5c5a007c',
    ROOF: '24eb8001a5216176e9f500f491591dc4f9d911ce2c9af15696b4bcb7dded9c7a',
}
PINS_PATH = WORK / 'unified-za-hotel-elevator-floor-trace-pins-01.json'
SELECTION_FRAME = 5120
ARRIVAL_FRAMES = {5280, 5400, 5550, 5800, 6090, 6360}
ROLES = ('field_scene', 'field_placement', 'navmesh', 'influence_map', 'room_message', 'menu_or_transition_candidate')
MENU_ANCHORS = (
    HOTEL_MESSAGE, HOTEL_MODEL_OWNER, 'arc/scriptluabinreleaseevent_ikevent_ik.blua.trpak',
    'arc/scriptluabinreleasemainmain.blua.trpak',
)
ROOM_MESSAGE = re.compile(r'arc/ik_messagedatenglishscriptt1_i\d{3}(?:_[a-z0-9]+)?\.tbl\.trpak\Z')
ELEVATOR_NAME = re.compile(r'elevator|map[_-]?change|floor[_-]?select')
SAMPLE_PER_ROLE = 2


def checked_outcome_pins(raw):
    pins = json.loads(raw)
    if not isinstance(pins, dict) or set(pins) != set(CONTROL_SHA):
        raise ValueError('Expected just the two reviewed elevator outcome pins')
    expected = {'receipt_sha256', 'trace_sha256', 'trace_rows', 'selection_frame_sha256',
                'arrival_frame', 'arrival_frame_sha256'}
    result = {}
    for label, row in pins.items():
        if (not isinstance(row, dict) or set(row) != expected
                or any(not isinstance(row[key], str) or not HEX_SHA.fullmatch(row[key])
                       for key in expected if key.endswith('_sha256'))
                or type(row['trace_rows']) is not int or not 0 < row['trace_rows'] <= 4096
                or type(row['arrival_frame']) is not int or row['arrival_frame'] not in ARRIVAL_FRAMES):
            raise ValueError('Fill all reviewed elevator outcome pins before the archive index is opened')
        frame = row['arrival_frame']
        result[label] = (CONTROL_SHA[label], row['receipt_sha256'], row['trace_sha256'], row['trace_rows'],
                         {SELECTION_FRAME: row['selection_frame_sha256'], frame: row['arrival_frame_sha256']})
    return result


def require_matched(controls):
    hold, second, roof = (controls[name] for name in (HOLD, SECOND, ROOF))
    shape = {'label', 'input', 'stop_frame', 'capture_frames'}
    stable = [{key: value for key, value in row.items() if key not in shape} for row in (hold, second, roof)]
    if (stable != [{'trace_reads': True, 'qa_save_seed': 'hotel-z9-arrival-save-01'}] * 3
            or {key: value for key, value in second.items() if key not in ('label', 'input')}
            != {key: value for key, value in roof.items() if key not in ('label', 'input')}
            or hold['stop_frame'] >= 5200
            or not hold['input'].endswith(',3900:A:10,4520:A:10')
            or second['input'] != hold['input'] + ',5200:A:10'
            or roof['input'] != hold['input'] + ',5000:DOWN:10,5200:A:10'):
        raise ValueError('Expected only one Down difference and the same accepted floor confirm')


def role(name):
    stem = name.lower()
    if stem.startswith('arc/worldik_scenefield'):
        if stem.endswith(('.trins.trpak', '.trsot.trpak')) or (
                stem.endswith('.trscn.trpak') and 'placement' in stem):
            return 'field_placement'
        if stem.endswith(('.trscn.trpak', '.trwld.trpak')):
            return 'field_scene'
    if stem.startswith('arc/fieldnavmesh') and stem.endswith('.trnm.trpak'):
        return 'navmesh'
    if stem.startswith('arc/ai_influence') and stem.endswith('.imap.trpak'):
        return 'influence_map'
    if ROOM_MESSAGE.fullmatch(stem):
        return 'room_message'
    if (stem.startswith(('arc/ui', 'arc/worldik_data', 'arc/worldik_obj_template', 'arc/script'))
            and stem.endswith(('.truiv.trpak', '.bin.trpak', '.tbl.trpak', '.trsot.trpak', '.blua.trpak'))
            and ELEVATOR_NAME.search(stem)):
        return 'menu_or_transition_candidate'
    return None


def compare(starts, names, size, traces):
    if any(stop > size for reads in traces.values() for _, _, stop, _ in reads):
        raise ValueError('A sealed archive request exceeds the stock archive extent')
    indexed_reads = {
        label: [row['pack'] for row in full_named_requests(starts, names, attribute(starts, names, reads, ()))
                if row['pack'] in MENU_ANCHORS or role(row['pack'])]
        for label, reads in traces.items()
    }
    wanted = set(MENU_ANCHORS).union(*indexed_reads.values())
    intervals = {name: (starts[i], starts[i + 1] - starts[i]) for i, name in enumerate(names) if name in wanted}
    whole = {}
    for label, reads in traces.items():
        first_exact = {}
        for ordinal, start, stop, ms in reads:
            first_exact.setdefault((start, stop - start), (ordinal, ms))
        whole[label] = {name: {'first_whole_read_ordinal': first_exact[intervals[name]][0],
                               'first_whole_read_trace_ms': first_exact[intervals[name]][1]}
                        for name in indexed_reads[label] if intervals[name] in first_exact}

    def coverage(name, label):
        return (dict(whole[label][name], status='exact_whole_read') if name in whole[label] else
                {'status': 'overlap_without_exact_whole_read' if pack_was_read(intervals.get(name), traces[label])
                 else 'no_overlap_in_retained_trace'})

    def evidence(name):
        return {'owner': name, 'archive_bytes': intervals[name][1] if name in intervals else None,
                'coverage': {label: coverage(name, label) for label in (HOLD, SECOND, ROOF)}}

    branches, initial = {}, {}
    for label in (HOLD, SECOND, ROOF):
        groups = {}
        initial[label] = {}
        for family in ROLES:
            names_read = [name for name in whole[label] if role(name) == family]
            names_read.sort(key=lambda name: whole[label][name]['first_whole_read_ordinal'])
            initial[label][family] = evidence(names_read[0]) if names_read else None
            if label != HOLD:
                new = [name for name in names_read if not pack_was_read(intervals[name], traces[HOLD])]
                groups[family] = {'whole_owners_with_no_hold_overlap': len(new),
                                  'first': [evidence(name) for name in new[:SAMPLE_PER_ROLE]]}
        if label != HOLD:
            branches[label] = groups
    return {'first_whole_owner_by_role': initial, 'whole_owner_differences_from_held_menu': branches,
            'exact_resident_menu_anchors': [evidence(name) for name in MENU_ANCHORS]}


def main():
    pins = checked_outcome_pins(bounded_bytes(PINS_PATH, 8 << 10))
    controls, traces = {}, {}
    for label in (HOLD, SECOND, ROOF):
        control, rows, _ = history(label, HOLD_PIN if label == HOLD else pins[label], authored_prefix='unified-za-')
        controls[label] = control
        traces[label] = archive_ranges(rows)
    require_matched(controls)
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the sealed private offline inputs')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    result = compare(starts, names, size, traces)
    if source_stamp(image) != before:
        raise ValueError('The original archive index source changed')
    print(json.dumps({**result, 'held_menu_ends_before_floor_confirm': True,
                      'floor_confirm_frame': 5200, 'reviewed_choice_frame': SELECTION_FRAME,
                      'trace_clock_aligned_to_presented_frames': False,
                      'owner_role_is_filename_attribution_only': True,
                      'pack_payloads_read': 0, 'destination_dispatch_verified': False}), flush=True)


if __name__ == '__main__':
    main()
