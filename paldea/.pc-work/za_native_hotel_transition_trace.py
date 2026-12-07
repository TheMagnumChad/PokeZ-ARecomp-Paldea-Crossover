"""Attribute already captured Hotel Z transition reads without opening pack payloads."""

from bisect import bisect_right
import json
import re
import sys
from uuid import UUID

from za_native_field_members import receipt
from za_native_hotel_door_placement import PEER, TARGET
from za_native_hotel_door_points import ENTRY, HELD, PACK_SIZE, PATH, SHA
from za_native_scene_delivery import HOTEL_PACK
from za_native_station_asset_identity import archive_reads, pack_was_read
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index


PHASE_ORDINAL, PHASE_MS = 2080, 66_615
WINDOW = (-2500, 1200)
SEMANTIC = re.compile(r'(?:map[_-]?(?:change|jump|warp|link)|warp|spawn|entrance|teleport|transition|placement)', re.I)
ROOM = re.compile(r't1_i001(?!\d)', re.I)
FIELD = re.compile(r'(?:gimmick|worldik_scene|worldik_field|script|mapdata|mapinfo|battlezone|\.lua(?:c)?\.trpak$)', re.I)
DOOR_CLASS = 'MapChangeDoor'
DOOR_CLASS_SPELLING = re.compile(r'map[_-]?change[_-]?door(?![a-z])', re.I)
DOOR_GLUE = UUID('79613b40a6d84e3c9a21e21b5e405ac3')


def require_entry_anchor(starts, names, reads, held):
    index = names.index(HOTEL_PACK)
    anchor = starts[index]
    anchor_end = starts[index + 1]
    if (anchor_end - anchor != PACK_SIZE
            or (PHASE_ORDINAL, anchor, anchor_end, PHASE_MS) not in reads
            or pack_was_read((anchor, PACK_SIZE), held)):
        raise ValueError('Expected the exact witnessed Hotel Z pack read absent in the outside control')


def identify(starts, names, reads, held):
    require_entry_anchor(starts, names, reads, held)
    rows = {}
    broad_overlaps = 0
    for ordinal, begin, end, millis in reads:
        offset = millis - PHASE_MS
        nearby = WINDOW[0] <= offset <= WINDOW[1]
        limit = min(len(names), bisect_right(starts, end - 1) + 1)
        first = max(0, bisect_right(starts, begin) - 1)
        if limit - first > 16:
            broad_overlaps += nearby
            continue
        for i in range(first, limit):
            name = names[i]
            if not name:
                continue
            strict = bool(SEMANTIC.search(name))
            room = bool(ROOM.search(name))
            if not (strict or nearby and (room or FIELD.search(name))):
                continue
            overlap = min(end, starts[i + 1]) - max(begin, starts[i])
            if overlap <= 0:
                continue
            info = rows.setdefault(i, {'pack': name, 'archive_width': starts[i + 1] - starts[i],
                                      'strict_transition_name': strict, 'exact_room_name_fragment': room,
                                      'first_observed_ms': millis, 'in_transition_window': []})
            info['first_observed_ms'] = min(millis, info['first_observed_ms'])
            if nearby and len(info['in_transition_window']) < 8:
                info['in_transition_window'].append({'ordinal': ordinal, 'ms_from_room_pack': offset,
                                                     'bytes_overlap': overlap, 'at_exact_pack_start': begin == starts[i],
                                                     'straddled_named_pack_interval': begin < starts[i] or end > starts[i + 1]})
    for i, row in rows.items():
        row['observed_outside_control'] = pack_was_read((starts[i], row['archive_width']), held)
    entries = list(rows.values())
    active = [row for row in entries if row['in_transition_window']]
    active.sort(key=lambda row: (not row['strict_transition_name'] and not row['exact_room_name_fragment'],
                                 row['observed_outside_control'], min(abs(r['ms_from_room_pack']) for r in row['in_transition_window'])))
    upstream = [row for row in entries if row['strict_transition_name'] and not row['in_transition_window']]
    upstream.sort(key=lambda row: (not row['exact_room_name_fragment'], row['observed_outside_control'], row['first_observed_ms']))
    return {'room_pack_anchor': {'ordinal': PHASE_ORDINAL, 'millis': PHASE_MS, 'pack_bytes': PACK_SIZE},
            'phase_bounds_ms_relative_to_anchor': WINDOW, 'phase_named_pack_candidates': active[:28],
            'other_exact_name_candidates': upstream[:16],
            'phase_candidates_total': len(active), 'other_candidates_total': len(upstream),
            'oversized_cross_intervals_omitted': broad_overlaps, 'pack_payloads_read': 0,
            'spawn_owner_or_template_consumption_verified': False}


def require_door_control(report):
    if (report['logical_path'], report['exact_original_sha256'], report['catalogue_owner']) != (PATH, SHA, HOTEL_PACK):
        raise ValueError('Expected the exact archived Hotel door control report')
    for witness, expected in zip(report['templates'], (TARGET, PEER), strict=True):
        expected_values = {'ik_FieldObjectComponent': DOOR_CLASS, 'trinity_GluePlugin': DOOR_GLUE.hex}
        matches = {(component['type'], field['text']) for component in witness['components']
                   for table in (component['nested_metadata'] or {}).get('tables', ())
                   for field in table.get('strict_text_witnesses', ()) if not field['path_shaped']}
        if witness['template'] != expected or not expected_values.items() <= matches:
            raise ValueError('Both exact class and glue witnesses are required on each door template')


def exact_door_candidates(starts, names, entered, held):
    require_entry_anchor(starts, names, entered, held)
    candidates = []
    for i, name in enumerate(names):
        if not name:
            continue
        lowered = name.casefold()
        class_token = bool(DOOR_CLASS_SPELLING.search(lowered))
        glue_token = DOOR_GLUE.hex in lowered or str(DOOR_GLUE) in lowered
        if class_token or glue_token:
            candidates.append((i, name, class_token, glue_token))
    if len(candidates) > 32:
        raise ValueError('Exact doorway catalogue candidates exceed the scope of the trace comparison')
    rows = []
    for i, name, class_token, glue_token in candidates:
        start, stop = starts[i:i + 2]
        overlap = [row for row in entered if row[1] < stop and row[2] > start]
        held_overlap = sum(row[1] < stop and row[2] > start for row in held)
        late = [row for row in overlap if WINDOW[0] <= row[3] - PHASE_MS <= WINDOW[1]]
        rows.append({'named_pack': name, 'exact_class_spelling': class_token, 'exact_glue_id_spelling': glue_token,
                     'entry_read_overlap_count': len(overlap), 'held_read_overlap_count': held_overlap,
                     'late_entry_read_overlap_count': len(late),
                     'late_entry_only_pack_overlap': bool(late) and held_overlap == 0,
                     'first_entry_read_ms': min((row[3] for row in overlap), default=None),
                     'late_entry_read_sample': [{'ordinal': ordinal, 'ms_from_room_pack': millis - PHASE_MS,
                                                  'exact_pack_start': begin == start,
                                                  'crossed_pack_boundary': begin < start or end > stop,
                                                  'overlap_bytes': min(end, stop) - max(begin, start)}
                                                 for ordinal, begin, end, millis in late[:8]]})
    return {'door_class': DOOR_CLASS, 'door_glue_id': DOOR_GLUE.hex, 'named_pack_matches': rows,
            'entry_anchor_ordinal': PHASE_ORDINAL, 'entry_anchor_ms': PHASE_MS, 'late_offsets_ms': WINDOW,
            'named_match_count': len(rows), 'pack_payloads_read': 0,
            'point_or_dispatch_owner_verified': False}


def main():
    if sys.argv[1:] not in ([], ['--door-class-names']):
        raise ValueError('Expected no argument or --door-class-names')
    checks = receipt(INPUT / 'input-receipt.json')
    if not all(checks[k] for k in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected local staged reference input')
    image = INPUT / 'za/romfs.bin'
    if image.resolve(strict=True) != image:
        raise ValueError('Expected the direct private ROMFS image')
    starts, names, size, _ = load_archive_index(image)
    entered, held = (archive_reads(run, size) for run in (ENTRY, HELD))
    if not entered or not held:
        raise ValueError('Both exact historical trace controls are required')
    if sys.argv[1:]:
        require_door_control(receipt(PRIVATE / 'runs/paldea-unified-za-supplied-hotel-door-control-01/child.log'))
        report = exact_door_candidates(starts, names, entered, held)
    else:
        report = identify(starts, names, entered, held)
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
