"""Project the sole taxi-label Lua child and its exact root closure relationship."""

from hashlib import sha256
import json
import runpy
from struct import iter_unpack
from time import monotonic

from violet_mother_script_registration import parse_chunk, root_layout
from za_academy_driver_message import HISTORIES, TALK
from za_academy_driver_taxi_script_binding import TAXI_LABELS
from za_academy_talk_script_binding import released_report
from za_native_hotel_blua_constants import (
    Archive, EVENT, INPUT, MAIN, PARSER, PARSER_SHA, TARGETS, _Budget,
    archive_members, fnv, owner_name, read_preloaded_member, source_stamp,
)
from za_native_hotel_blua_marker_uses import (
    CALL, CLOSURE, EQ, EVENT_SHA, EXTRAARG, GETFIELD, GETTABUP, GETUPVAL, IDENTIFIER,
    LOADK, LOADKX, MOVE, SETFIELD, SETTABLE, SETTABUP, TAILCALL, checked_flow, decode, inspect_prototype,
)
from za_native_station_blua_pack_preflight import DECODED_BYTES, KEY
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges, history


JOB = 'paldea-unified-za-academy-driver-taxi-script-binding-01'
PROOF_SHA = '2ae9872bd6aff32185f5b606b1ac1bcaf62c4e7ae753ddccef3888f3c84356f7'
CHILD, WINDOW = 6210, 12
GETTABLE = 12


def accepted_probe():
    prior = released_report(JOB, PROOF_SHA)['preloaded_member_reports']
    event, main = prior[EVENT], prior[MAIN]
    witness, = event['prototype_nesting_sample']
    if (event['prototypes'] != 7388 or event['sample_truncated'] or event['matched_prototypes'] != 1
            or event['exact_constant_occurrences'] != dict.fromkeys(TAXI_LABELS, 1)
            or any(main['exact_constant_occurrences'].values())
            or (witness['root_to_prototype_child_ordinals'], witness['depth'], witness['own_child_prototype_count'],
                witness['upvalue_count']) != ([CHILD], 2, 3, 1)):
        raise ValueError('The exact prior direct-child taxi label evidence changed')
    return witness


def identifier(key):
    return key.decode('ascii') if isinstance(key, bytes) and IDENTIFIER.fullmatch(key) else None


def root_window(words, constants, anchor, stack):
    """Track just direct environment/field operands and the one exact closure."""
    regs, stores, calls = {}, [], []
    for pc, word in enumerate(words):
        op, a, k, b, c, bx = decode(word)
        base, left, right = (regs.get(reg) for reg in (a, b, c))
        if op == MOVE and not k and c == 0 and max(a, b) < stack:
            regs[a] = left
        elif op in (LOADK, LOADKX) and a < stack:
            slot = bx if op == LOADK else None
            if op == LOADKX and pc + 1 < len(words) and words[pc + 1] & 127 == EXTRAARG:
                slot = words[pc + 1] >> 7
            name = identifier(constants.get(slot))
            regs[a] = ('key', name) if name else None
        elif op == EXTRAARG and pc and words[pc - 1] & 127 == LOADKX:
            continue
        elif op == GETUPVAL and b == 0 and a < stack and not k and c == 0:
            regs[a] = ('path', ())
        elif op in (GETTABUP, GETTABLE, GETFIELD) and a < stack and not k:
            source = ('path', ()) if op == GETTABUP and b == 0 else left if op != GETTABUP and b < stack else None
            key = right[1] if right and right[0] == 'key' else None
            if op != GETTABLE:
                key = identifier(constants.get(c))
            regs.clear()
            if source and source[0] == 'path' and key and len(source[1]) < 4:
                regs[a] = ('path', (*source[1], key))
        elif op == CLOSURE and a < stack:
            regs[a] = ('target_closure',) if pc == anchor and bx == CHILD else None
        elif op in (SETTABUP, SETTABLE, SETFIELD) and not k and c < stack and right == ('target_closure',):
            source = ('path', ()) if op == SETTABUP and a == 0 else base if op != SETTABUP and a < stack else None
            key = left[1] if left and left[0] == 'key' else None
            if op != SETTABLE:
                key = identifier(constants.get(b))
            if source and source[0] == 'path' and key:
                stores.append({'relative_word_ordinal': pc, 'environment_path': [*source[1], key]})
            regs.clear()
        elif op in (CALL, TAILCALL) and base and base[0] == 'path' and 1 < b <= 9 and a + b <= stack:
            args = [regs.get(reg) for reg in range(a + 1, a + b)]
            if args.count(('target_closure',)) == 1:
                calls.append({'relative_word_ordinal': pc, 'environment_callee_path': list(base[1]),
                              'closure_argument_index': args.index(('target_closure',)) + 1,
                              'identifier_arguments': [{'index': i, 'symbol': arg[1]} for i, arg in enumerate(args, 1)
                                                       if arg and arg[0] == 'key']})
            regs.clear()
        else:
            regs.clear()
    return stores, calls


def registration(code, constants, stack):
    matches = []
    for pc, (word,) in enumerate(iter_unpack('<I', code)):
        if word & 127 == CLOSURE and word >> 15 == CHILD:
            matches.append(pc)
            if len(matches) > 1:
                return {'status': 'multiple_exact_root_closure_sites_withheld'}
    if not matches:
        return {'status': 'no_exact_root_closure_site'}
    at, = matches
    left, right = max(0, at - WINDOW), min(len(code) // 4, at + WINDOW + 1)
    window = tuple(word for word, in iter_unpack('<I', code[left * 4:right * 4]))
    stores, calls = root_window(window, constants, at - left, stack)
    for row in stores + calls:
        row['root_word_ordinal'] = left + row.pop('relative_word_ordinal')
    return {'status': ('unique_rooted_symbol_assignment' if len(stores) == 1 and not calls else
                       'rooted_call_passes_exact_closure' if len(calls) == 1 and not stores else
                       'root_relationship_absent_or_ambiguous'), 'root_closure_word_ordinal': at,
            'window_words': right - left, 'rooted_stores': stores, 'rooted_closure_calls': calls,
            'root_runtime_reachability_verified': False}


def reached(edges, start, skip=None):
    seen, queue = set(), [start]
    while queue:
        at = queue.pop()
        if at not in seen and at != skip:
            seen.add(at)
            queue.extend(edges[at])
    return seen


def exclusive_branch(words, sites):
    flow = checked_flow(words)
    if flow is None or len(set(sites.values())) != 2:
        return {'status': 'literal_use_sites_or_control_flow_withheld'}
    _, reachable, edges = flow
    split = []
    for pc in sorted(reachable):
        if pc >= min(sites.values()) or not EQ <= words[pc] & 127 <= 67 or len(edges[pc]) != 2:
            continue
        first, second = (reached(edges, target, skip=pc) for target in edges[pc])
        first_labels = [name for name, at in sites.items() if at in first]
        second_labels = [name for name, at in sites.items() if at in second]
        if (len(first_labels) == len(second_labels) == 1 and first_labels != second_labels
                and not set(sites.values()).intersection(reached(edges, 0, skip=pc))):
            split.append({'condition_word_ordinal': pc, 'fallthrough_side_label': second_labels[0],
                          'paired_jump_side_label': first_labels[0]})
    return {'status': 'unique_exclusive_conditional_split' if len(split) == 1 else 'exclusive_split_absent_or_ambiguous',
            'split_witness': split[0] if len(split) == 1 else None, 'predicate_meaning_verified': False}


def inspect_child(payload, chunk, start, stop, witness):
    words = None
    uses, sites = {}, {}

    def retain_words(own_words, *_):
        nonlocal words
        words = own_words

    for label in TAXI_LABELS:
        fields, calls = [], []

        def call(load, use, fingerprint, position, count):
            keys = fields[-1] if len(fields) == len(calls) + 1 else ()
            names = [identifier(key) for key in keys]
            calls.append({'load_word_ordinal': load, 'call_word_ordinal': use,
                          'argument_position_1_based': position, 'fixed_argument_count': count,
                          'rooted_field_fingerprint': fingerprint,
                          'rooted_callee_path': names if names and all(names) else None})

        result = inspect_prototype(payload, chunk, start, stop, witness, literal=label.encode('ascii'),
                                   keep_field_keys=fields.append, exact_literal_site=retain_words,
                                   record_exact_literal_call=call)
        uses[label] = {'use_projection': result, 'rooted_direct_calls': calls}
        if not result.get('witnesses_truncated') and len(witnesses := result.get('witnesses', [])) == 1:
            sites[label] = witnesses[0]['use_word_ordinal']
    return uses, exclusive_branch(words, sites) if words and len(sites) == len(TAXI_LABELS) else {
        'status': 'literal_use_sites_or_control_flow_withheld'}


def inspect_handler(payload, chunk, witness):
    parsed, children, _ = parse_chunk(payload, chunk, [])
    if parsed['stats']['prototypes'] != 7388 or not CHILD < len(children):
        raise ValueError('The exact event Lua direct child bounds changed')
    reader = chunk(payload, [], seconds=3, max_selected=1)
    if reader.header() != 1:
        raise ValueError('The exact root environment changed')
    reader.string()
    reader.varint()
    reader.varint()
    params, vararg, stack = reader.byte(), reader.byte(), reader.byte()
    if params != 0 or vararg not in (0, 1) or stack < 2:
        raise ValueError('The exact root metadata changed')
    code, constants = root_layout(payload, chunk, children, IDENTIFIER.fullmatch)
    binding = registration(code, constants, stack)
    uses, branches = inspect_child(payload, chunk, *children[CHILD], witness)
    return binding, uses, branches


def main():
    witness = accepted_probe()
    _, rows, cuts = history(TALK, HISTORIES[TALK], authored_prefix='unified-za-')
    start, width = TARGETS[EVENT]
    reads = [row for row in archive_ranges(rows) if row[1:3] == (start, start + width) and row[3] < cuts[3220]]
    if len(reads) != 1 or sha256(bounded_bytes(PARSER, 128 << 10)).hexdigest() != PARSER_SHA:
        raise ValueError('The exact script preload or cached parser changed')
    chunk = runpy.run_path(str(PARSER))['Chunk']
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 22
    if image.resolve(strict=True) != image or fnv(EVENT) != KEY:
        raise ValueError('The exact event resource path changed')
    owners = archive_members(image, stamp[0], {KEY}, budget)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        row, payload = read_preloaded_member(archive, EVENT, owners[KEY], [reads], None, DECODED_BYTES)
        if (payload is None or (len(payload), row['decoded_sha256']) != (DECODED_BYTES, EVENT_SHA)
                or set(archive.opened) != {owner_name(EVENT)} or archive.total_read != width or source_stamp(image) != stamp):
            raise ValueError('The exact decoded event member or read scope changed')
    binding, uses, branches = inspect_handler(payload, chunk, witness)
    print(json.dumps({'kind': 'za_academy_driver_exact_taxi_handler', 'prior_projection_sha256': PROOF_SHA,
                      'member_sha256': EVENT_SHA, 'direct_root_child': CHILD, 'registration': binding,
                      'literal_use': uses, 'branch_relationship': branches, 'native_handler_verified': False,
                      'script_executed_or_words_emitted': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
