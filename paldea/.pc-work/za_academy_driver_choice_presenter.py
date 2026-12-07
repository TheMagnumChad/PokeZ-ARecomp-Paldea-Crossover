"""Join the actual Academy Driver choice screen to its exact retained native evidence."""

from hashlib import sha256
import json
import runpy
from struct import iter_unpack
from time import monotonic
from unicodedata import normalize

from add_delibitite_messages import labels, message
from violet_mother_script_registration import parse_chunk, root_layout
from za_academy_driver_authored_replies import TABLE, TEXT, prepared_replies
from za_academy_driver_message import HISTORIES, TALK
from za_academy_driver_taxi_handler import (CHILD, DECODED_BYTES, EVENT, EVENT_SHA, KEY, PARSER, PARSER_SHA,
                                            TARGETS, accepted_probe, registration)
from za_native_hotel_blua_constants import read_preloaded_member
from za_native_hotel_blua_marker_uses import CALL, EXTRAARG, IDENTIFIER, LOADK, NEWTABLE, SETLIST, checked_flow, decode
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_station_threshold_trace import attribute
from za_native_trace_packs import INPUT, load_archive_index
from violet_scene_dependencies import Archive, _Budget, archive_members
from violet_scene_stage import source_stamp


RUN = 'academy-stock-driver-next-01'
PINS = ('37022f0761ce9cc153de1865fc57a0d5fa6d2ff6370694c73f2e846d17a6dc33',
        '312f7a9501da08cbad1f1759d5707e69266b694998271c16ef44ed0567cf5784',
        'c4b1e84a0def54cebcddff4f7203a756441f6a2b223034d12c0e2eb3512e9251', 1407,
        {3530: '7e22f4c3217e1901e348903bd0cfd717c1758b98e2ca389ccc0b39fe05f735e9',
         4190: '1d42fdba023569c55363e0a71cc6ad23fd8f41dea8e4356b0105b9964f26ba7a'})
WINDOW = ((1402, 0x10c27d120, 0x10c284400, 64772), (1403, 0x5eeecc10, 0x5eeece10, 64772))
HANDLER = 'paldea-unified-za-academy-driver-taxi-handler-01'
HANDLER_SHA = '93533c93e93aa635f3c1776339a18b993d4e473b10de7c198992f175226b00df'
CHOICES = ('A major location', 'A plaza', 'A Pokémon Center', 'A café', 'A restaurant', "I'm good, thanks")
MAX_WORDS, MAX_CONSTANTS = 384, 192


def retained_window():
    current, rows, cuts = history(RUN, PINS, authored_prefix='unified-za-')
    old, held, _ = history(TALK, HISTORIES[TALK], authored_prefix='unified-za-')
    if (current['input'] != old['input'] + ',3660:A:10' or current['qa_save_seed'] != old['qa_save_seed']
            or not 3530 < 3660 < 3770):
        raise ValueError('The retained Academy Driver run differs by more than the one boundary press')
    live, before = archive_ranges(rows), archive_ranges(held)
    if (tuple(row for row in live if cuts[3530] < row[3] < cuts[4190]) != WINDOW
            or any(lo < stop and start < hi for _, lo, hi, _ in before for _, start, stop, _ in WINDOW)):
        raise ValueError('The two exact first-choice archive intervals changed or occur in the held trace')
    return live, before


def match_bank(files, original_count):
    if original_count != 141:
        raise ValueError('Expected the exact 141 original taxi message records')
    names = labels(files[TABLE])[:original_count]
    found = {choice: [] for choice in CHOICES}
    for ordinal, (name, _) in enumerate(names):
        text, _, _ = message(files[TEXT], ordinal)
        if not text.endswith('\0'):
            continue
        displayed = normalize('NFC', text[:-1]).replace('’', "'")
        if displayed in found:
            found[displayed].append({'label': name, 'message_row_zero_based': ordinal})
    return [{'visual_index_zero_based': index, 'exact_taxi_label_matches': found[choice]}
            for index, choice in enumerate(CHOICES)]


def ordered_constructor(words, slots, stack):
    flow = checked_flow(words)
    if flow is None:
        return None
    if len(slots) != 6 or len(set(slots)) != 6:
        return []
    _, reached, edges = flow
    matches = []
    for start, word in enumerate(words[:-8]):
        op, base, _, _, _, _ = decode(word)
        if (op != NEWTABLE or start not in reached or base + 6 >= stack or words[start + 1] & 127 != EXTRAARG
                or any(start < target <= start + 8 for source in reached if not start <= source <= start + 8
                       for target in edges[source])):
            continue
        checks = [decode(word) for word in words[start + 2:start + 8]]
        if any((op, dest, key) != (LOADK, base + index, slot)
               for index, ((op, dest, _, _, _, key), slot) in enumerate(zip(checks, slots, strict=True), 1)):
            continue
        if decode(words[start + 8])[:5] != (SETLIST, base, 0, 6, 0):
            continue
        direct = False
        if start + 9 < len(words) and base and not any(
            start + 9 in edges[source] for source in reached if source != start + 8
        ):
            op, fn, k, inputs, outputs, _ = decode(words[start + 9])
            direct = (op, fn, k, inputs, outputs) == (CALL, base - 1, 0, 2, 2)
        matches.append({'constructor_word_ordinal': start, 'ordered_fixed_items': 6,
                        'immediate_call_with_single_list_argument_and_one_result': direct})
        if len(matches) > 4:
            raise ValueError('Exact taxi choice builder matches exceeded the small scope')
    return matches


def individual_scope(payload, chunk, start, stop, index, names):
    data = memoryview(payload)[start:stop]
    reader = chunk(data, [], seconds=2, max_selected=1)
    reader.string()
    reader.varint()
    reader.varint()
    _, _, stack = reader.byte(), reader.byte(), reader.byte()
    count = reader.varint()
    code = reader.skip(count * 4)
    consts = reader.varint()
    view = {'prototype_path': index, 'word_count': count, 'constant_count': consts}
    if count > MAX_WORDS or consts > MAX_CONSTANTS:
        return view | {'status': 'exact_own_body_above_operand_bound'}
    slots = {name: [] for name in names}
    for slot in range(consts):
        tag = reader.byte()
        if tag in (4, 20):
            at, size = reader.string(required=True)
            literal = bytes(data[at:at + size])
            if literal in slots:
                slots[literal].append(slot)
        elif tag in (3, 19):
            reader.skip(8)
        elif tag not in (0, 1, 17):
            raise ValueError('The exact original Taxi local constant format changed')
    found = [len(slots[name]) for name in names]
    constructors = []
    if len(names) == 6 and found == [1] * 6:
        words = tuple(word for word, in iter_unpack('<I', data[code:code + count * 4]))
        constructors = ordered_constructor(words, tuple(slots[name][0] for name in names), stack)
    status = 'bounded_choice_label_projection' if constructors is not None else 'control_flow_outside_proven_subset'
    return view | {'status': status, 'constant_matches_in_visual_order': found,
                   'exact_ordered_constructors': constructors or []}


def local_choice_family(payload, chunk, names):
    witness = accepted_probe()
    prior = released_report(HANDLER, HANDLER_SHA)
    if prior['member_sha256'] != EVENT_SHA or prior['direct_root_child'] != CHILD:
        raise ValueError('The exact prior Driver closure identity changed')
    descendants = []
    summary, children, _ = parse_chunk(payload, chunk, [], selected_child=CHILD, record_own_child=descendants.append)
    if (summary['stats']['prototypes'] != 7388 or len(descendants) != witness['own_child_prototype_count']
            or len(descendants) != 3 or CHILD >= len(children)):
        raise ValueError('The sealed original taxi closure family changed')
    root = chunk(payload, [], seconds=2, max_selected=1)
    if root.header() != 1:
        raise ValueError('The exact safe root environment changed')
    root.string()
    root.varint()
    root.varint()
    _, _, stack = root.byte(), root.byte(), root.byte()
    code, constants = root_layout(payload, chunk, children, IDENTIFIER.fullmatch)
    if registration(code, constants, stack) != prior['registration']:
        raise ValueError('The retained exact Taxi prototype registration changed')
    confirmed = [(children[CHILD], [CHILD]), *((child[:2], [CHILD, index]) for index, child in enumerate(descendants))]
    return [individual_scope(payload, chunk, *span, index, names) for span, index in confirmed]


def probe():
    live, held = retained_window()
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    starts, names, _, _ = load_archive_index(image)
    owners = attribute(starts, names, WINDOW, held)
    ordered = match_bank(*prepared_replies())
    literals = [item['exact_taxi_label_matches'][0]['label'].encode('ascii') for item in ordered
                if len(item['exact_taxi_label_matches']) == 1]
    scopes = []
    if len(literals) == len(CHOICES) and len(set(literals)) == len(literals):
        if sha256(bounded_bytes(PARSER, 128 << 10)).hexdigest() != PARSER_SHA:
            raise ValueError('The exact compiled-script parser changed')
        start, width = TARGETS[EVENT]
        reads = [row for row in live if row[1:3] == (start, start + width) and row[0] < WINDOW[0][0]]
        if len(reads) != 1:
            raise ValueError('The exact event Lua was not fully preloaded before the observed choice')
        budget = _Budget()
        budget.deadline = monotonic() + 25
        catalogue = archive_members(image, stamp[0], {KEY}, budget)
        with image.open('rb') as stream:
            archive = Archive(image, stream, budget)
            meta, payload = read_preloaded_member(archive, EVENT, catalogue[KEY], [reads], None, DECODED_BYTES)
            if payload is None or (len(payload), meta['decoded_sha256']) != (DECODED_BYTES, EVENT_SHA) or archive.total_read != width:
                raise ValueError('The exact original compiled event or archive scope changed')
        scopes = local_choice_family(payload, runpy.run_path(str(PARSER))['Chunk'], literals)
    if source_stamp(image) != stamp:
        raise ValueError('The original stock source changed during the bounded Driver choice projection')
    return {'kind': 'za_academy_driver_choice_presenter_scope', 'retained_choice_receipt_sha256': PINS[1],
            'reviewed_choice_frame_sha256': PINS[4][4190], 'exact_new_archive_reads': owners,
            'ordered_stock_taxi_bank_labels': ordered, 'bounded_exact_taxi_closure_family': scopes,
            'accepted_choice_or_native_callback_verified': False, 'game_words_or_data_emitted': False}


if __name__ == '__main__':
    print(json.dumps(probe(), allow_nan=False), flush=True)
