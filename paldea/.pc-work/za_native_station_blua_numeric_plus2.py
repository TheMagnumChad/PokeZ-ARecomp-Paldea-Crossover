"""Prove one same-width stock station numeric control entirely in memory."""

from hashlib import sha256
import json
from math import isfinite
from struct import pack, unpack_from
import sys

from za_native_hotel_blua_marker_uses import (
    CALL, EQK, EVENT_SHA, GETFIELD, GETTABUP, GETUPVAL, LOADK, LOADKX, LOADNIL, MAX_CONSTANTS, MOVE,
    RETURN, RETURN1, SETFIELD, SETI, SETTABLE, SETTABUP, block_entries, decode,
)
from za_native_instance_owner_inventory import pinned
from za_native_station_blua_area_argument import (
    EVENT, MAX_CAPTURE_CHILDREN, STATION_PATH_SHA, accepted_fixed_call, accepted_inputs, accepted_single_result,
    compare_member, inspected_members,
)
from za_native_station_blua_saved_position import accepted_numeric_sources
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import PRIVATE


EVENT_SIZE = 7_666_228
PRIOR_JOB = 'paldea-unified-za-station-blua-numeric-plus2-01'
PRIOR_SHA = '9d280eb91849bd1bdf284d99e4b844b7fc29a10bf18a75d8fa2c9bfa0dafdb2c'
SELF, MMBINK, RETURN0 = 20, 48, 71
EXACT_CALL = {'status': 'direct_rooted_fixed_call', 'path_sha256': STATION_PATH_SHA,
              'argument_position_1_based': 1, 'fixed_argument_count': 7}
EXACT_SOURCES = [{'argument_position_1_based': index,
                  'provenance': 'tagged_numeric_constant' if index <= 4 else 'immediate_numeric'}
                 for index in range(2, 8)]
EXACT_SHAPE = {'exact_tagged_station_constants': 1, 'matching_prototypes': 1, 'matched_four_arg_calls': 0,
               'whole_match_sample_withheld': False, 'prototypes_analyzed': 1,
               'prototypes_outside_accepted_operand_or_flow_bounds': 0,
               'prototypes_outside_exact_direct_child_shape': 0}


class Refused(ValueError):
    """The exact candidate lacked a bounded structural witness."""


def immediate_captures(data, parser, first, parent_end, count, stack, parent_upvalues, spans):
    """Read only the declared immediate child upvalue descriptors."""
    if not 0 <= count <= MAX_CAPTURE_CHILDREN:
        raise Refused(['immediate_child_count_outside_bound'])
    if len(spans) != count or not 0 <= first <= parent_end <= len(data):
        raise Refused(['immediate_child_spans_not_exact'])
    captured = set()
    for start, end, expected in spans:
        if start != first or not start < end <= parent_end:
            raise Refused(['immediate_child_spans_not_exact'])
        first = end
        view = memoryview(data)[start:end]
        reader = parser['Chunk'](view, [], seconds=1, max_selected=1)
        try:
            reader.string()
            reader.varint()
            reader.varint()
            reader.skip(3)
            reader.skip(reader.varint(1_000_000) * 4)
            for _ in range(reader.varint(MAX_CONSTANTS)):
                tag = reader.byte()
                if tag in (4, 20):
                    reader.string(required=True)
                elif tag in (3, 19):
                    reader.skip(8)
                elif tag not in (0, 1, 17):
                    raise ValueError('unsupported child constant tag')
            count_upvalues = reader.varint(255)
            at = reader.skip(3 * count_upvalues)
        except (ValueError, parser['LeadError']):
            raise Refused(['immediate_child_metadata_outside_supported_subset']) from None
        if count_upvalues != expected or at + 3 * count_upvalues > len(view):
            raise Refused(['immediate_child_descriptor_extent_not_exact'])
        for offset in range(at, at + 3 * count_upvalues, 3):
            in_stack, index, kind = view[offset:offset + 3]
            if in_stack not in (0, 1) or kind > 3 or index >= (stack if in_stack else parent_upvalues):
                raise Refused(['immediate_child_upvalue_descriptor_malformed'])
            if in_stack:
                captured.add(index)
    return captured


def constant_references(words, slot):
    """Match only this own constant slot in Lua 5.4's constant operands."""
    hits = []
    for pc, word in enumerate(words):
        op, _, k, b, c, bx = decode(word)
        if ((op == LOADK and bx == slot)
                or (op == LOADKX and words[pc + 1] >> 7 == slot)
                or (op in (SETTABUP, SETFIELD, MMBINK, EQK) and b == slot)
                or ((op in (GETTABUP, GETFIELD) or 22 <= op <= 31) and c == slot)
                or (op in (SETTABUP, SETTABLE, SETI, SETFIELD, SELF) and k and c == slot)):
            hits.append(pc)
    return hits


def pure_register_access(word, stack, upvalues):
    op, a, _, b, _, _ = decode(word)
    if a >= stack:
        return None
    if op == MOVE and b < stack:
        return (b,), (a,)
    if op in (1, 2, LOADK, 5, 7) or (op == GETUPVAL and b < upvalues):
        return (), (a,)
    if op == LOADNIL and a + b < stack:
        return (), range(a, a + b + 1)
    return None


def argument_blocker(words, stack, upvalues, captured, call, base, position, slot, load):
    flow = block_entries(words)
    if flow is None:
        return 'control_flow_outside_supported_subset'
    if not 0 <= load < call < len(words):
        return 'load_or_call_word_span_outside_bound'
    entries, reachable = flow
    target = base + position
    op, a, _, b, c, _ = decode(words[call])
    load_op, load_reg, _, _, _, load_slot = decode(words[load])
    if ((op, a, b) != (CALL, base, 8) or not 0 < c or base + 8 > stack or base + c - 1 > stack
            or (load_op, load_reg, load_slot) != (LOADK, target, slot)
            or load not in reachable or call not in reachable
            or any(pc in entries for pc in range(load + 1, call + 1))):
        return 'direct_same_block_load_unproved'
    if constant_references(words, slot) != [load]:
        return 'constant_slot_not_exclusively_referenced'
    if target in captured:
        return 'argument_register_captured_by_immediate_child'
    for pc in range(load + 1, call):
        access = pure_register_access(words[pc], stack, upvalues)
        if access is None or target in access[0] or target in access[1]:
            return 'exclusive_register_use_before_call_unproved'
    if target in range(base, base + c - 1):
        return None
    for pc in range(call + 1, len(words)):
        if pc in entries:
            break
        op, a, _, b, c, _ = decode(words[pc])
        if op in (RETURN, RETURN0, RETURN1):
            if (op == RETURN0 or (op == RETURN1 and a < stack and a != target)
                    or (op == RETURN and b > 0 and c == 0 and a + b - 1 <= stack
                        and target not in range(a, a + b - 1))):
                return None
            break
        access = pure_register_access(words[pc], stack, upvalues)
        if access is None or target in access[0]:
            break
        if target in access[1]:
            return None
    return 'register_death_after_call_unproved'


def derive_control(site, parser):
    original, start, end, words, stack, upvalues, children, call, base, origins, first_child, child_spans = site
    if len(origins) != 3 or not 0 <= start < end <= len(original):
        raise ValueError('The three exact tagged origins did not reproduce within bounds')
    for _, _, fmt, at in origins:
        if not (start < at and at + 8 <= end and
                ((fmt == '<d' and original[at - 1] == 19) or (fmt == '<q' and original[at - 1] == 3))):
            raise ValueError('An exact tagged numeric span escaped its declared encoding or bounds')
    captured = immediate_captures(original, parser, first_child, end, children, stack, upvalues, child_spans)
    blockers = set()
    for position, (slot, load, fmt, at) in enumerate(origins, 2):
        if fmt != '<d':
            continue
        before = unpack_from(fmt, original, at)[0]
        if not isfinite(before):
            blockers.add('binary64_argument_not_finite')
            continue
        after = before + 2.0
        if not isfinite(after):
            blockers.add('exact_binary64_delta_unrepresentable')
            continue
        num_before, den_before = before.as_integer_ratio()
        num_after, den_after = after.as_integer_ratio()
        if num_after * den_before - num_before * den_after != 2 * den_before * den_after:
            blockers.add('exact_binary64_delta_unrepresentable')
            continue
        blocker = argument_blocker(words, stack, upvalues, captured, call, base, position, slot, load)
        if blocker:
            blockers.add(blocker)
            continue
        old = original[at:at + 8]
        new = pack(fmt, after)
        control = original[:at] + new + original[at + 8:]
        restored = control[:at] + old + control[at + 8:]
        before_digest = sha256(original).hexdigest()
        restored_digest = sha256(restored).hexdigest()
        if (pack(fmt, before) != old or new == old or unpack_from(fmt, control, at)[0] != after
                or len(control) != len(original) or original[:at] != control[:at]
                or original[at + 8:] != control[at + 8:] or restored_digest != before_digest):
            raise ValueError('The one-cell binary64 control failed exact in-memory readback')
        return control, {'status': 'one_exclusive_binary64_control_proved', 'argument_position_1_based': position,
                         'decoded_bytes': len(original), 'original_sha256': before_digest,
                         'control_sha256': sha256(control).hexdigest(), 'restored_sha256': restored_digest,
                         'only_one_numeric_cell_changed': True, 'exact_binary64_delta_proved': True,
                         'immediate_child_register_noncapture_proved': True,
                         'immediate_child_prototypes_checked': children,
                         'unique_direct_load_and_register_lifetime_proved': True}
    raise Refused(sorted(blockers) or ['no_binary64_argument'])


def patch_event_member(original, parser):
    """Return a private in-memory trial buffer after exact identity and lifetime checks."""
    if type(original) is not bytes or len(original) != EVENT_SIZE or sha256(original).hexdigest() != EVENT_SHA:
        raise ValueError('Expected the exact authenticated stock event member')
    sites = []
    observed = compare_member(original, parser, single_use=True, argument_provenance=True, numeric_site=sites.append)
    if (observed.pop('literal_consumption', None) != EXACT_CALL
            or observed.pop('remaining_argument_provenance', None) != EXACT_SOURCES
            or observed != EXACT_SHAPE or len(sites) != 1):
        raise ValueError('Expected one sealed station call, tagged origins, and exact private site')
    return derive_control(sites[0], parser)


def check_prior_refusal():
    run = PRIVATE / 'runs' / PRIOR_JOB
    release = json.loads(bounded_bytes(run / 'profile.json', 64 << 10))
    prior = pinned(run / 'child.log', PRIOR_SHA)
    expected = {'status': 'bounded_refusal', 'blocker_categories': ['register_lifetime_outside_supported_shape'],
                'decoded_bytes': EVENT_SIZE, 'original_sha256': EVENT_SHA, 'control_written_or_executed': False}
    if ((release['label'], release['status'], release['exit_code']) != (PRIOR_JOB, 'passed', 0)
            or not all(release[key] is True for key in ('all_children_exited', 'lease_released')) or prior != expected):
        raise ValueError('The earlier sealed station control refusal did not reproduce')


def main():
    args = sys.argv[1:]
    if args not in ([], ['--check-prior-refusal']):
        raise ValueError('Expected the optional sealed prior-refusal check')
    if args:
        check_prior_refusal()
    prior = accepted_inputs()
    expected = accepted_single_result(prior)
    call = accepted_fixed_call(prior)
    sources = accepted_numeric_sources(prior, call)
    if ((prior[EVENT]['decoded_bytes'], prior[EVENT]['decoded_sha256']) != (EVENT_SIZE, EVENT_SHA)
            or call != EXACT_CALL or sources != EXACT_SOURCES):
        raise ValueError('The archived station source seals did not reproduce')
    outcomes = []

    def inspect(payload, parser):
        try:
            _, proof = patch_event_member(payload, parser)
        except Refused as exc:
            proof = {'status': 'bounded_refusal', 'blocker_categories': exc.args[0],
                     'decoded_bytes': EVENT_SIZE, 'original_sha256': EVENT_SHA}
        outcomes.append(proof)

    observed, = inspected_members(prior, single_use=True, argument_provenance=True, event_observer=inspect)
    if (observed.pop('literal_consumption') != call or observed.pop('remaining_argument_provenance') != sources
            or observed != expected or len(outcomes) != 1):
        raise ValueError('The exact stock receipt replay and scoped observer did not agree')
    if args:
        outcomes[0]['prior_refusal_sha256'] = PRIOR_SHA
    print(json.dumps({**outcomes[0], 'control_written_or_executed': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
