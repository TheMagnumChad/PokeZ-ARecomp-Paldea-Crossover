"""Check the exact station literal against the previously verified Hotel script argument shape."""

from hashlib import sha256
import json
import runpy
import sys
from time import monotonic

from violet_mother_script_registration import parse_chunk, root_layout
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_hotel_blua_companion_binding import NAMED_SHA, PATH_SHA
from za_native_hotel_blua_constants import (
    EVENT, MAIN, MAX_DECODED, PARSER, PARSER_SHA, TARGETS, owner_name, prerequisites, read_preloaded_member, report_constants,
)
from za_native_hotel_blua_marker_uses import PRIOR_SHA, TARGET as HOTEL_TOKEN, inspect_prototype
from za_native_instance_owner_inventory import pinned
from za_native_station_profile_diff import bounded_bytes
from za_native_station_save_location_token import STATION, prerequisites as station_prerequisites
from za_native_trace_packs import INPUT, PRIVATE


STATION_SHA = 'ca626657dc4ab87a4cf07758fd31e0912adfcfa249bd3a3a19ca900cda4db577'
LITERAL = STATION[:-1]
MARKER = 'station_area_token'
LUA_FORMAT = '5.4_format0_little_endian_4_8_8'
SINGLE_JOB = 'paldea-unified-za-station-blua-area-argument-01'
SINGLE_SHA = '483e2bff344aeb52dd5f9ddb178accb43717a09fb241c78df11df1c1a0eda158'
USE_JOB = 'paldea-unified-za-station-blua-single-use-01'
USE_SHA = 'b1075324653a92b6218e0cfc5a03b5a3ea37d96759aaaa21171cb600e1e5d99b'
STATION_PATH_SHA = '91317c2a2de043cfe1f6512bd7739e68b27a84784b048f55f559a11bc8432937'
MAX_CAPTURE_CHILDREN = 16


def accepted_inputs():
    station_prerequisites()
    runs = PRIVATE / 'runs'
    saved = pinned(runs / 'paldea-unified-za-station-save-location-token-01/child.log', STATION_SHA)
    if saved != {'status': 'matched_station_literal', 'station_record_prefix_bytes_decoded': len(STATION),
                 'station_exact_nul_terminated_literal_match': True}:
        raise ValueError('The independent exact station token witness changed')
    named = pinned(runs / 'paldea-unified-za-supplied-hotel-blua-named-call-shape-01/child.log', NAMED_SHA)
    rows = [call for child in named['prototypes'] for call in child['rooted_call_shapes']]
    if (named['literal_sha256'] != sha256(HOTEL_TOKEN).hexdigest() or len(rows) != 16
            or any(row['literal_argument_positions_1_based'] != [1] or row['fixed_argument_count'] != 4
                   or not exact_field(row['field_path']) for row in rows)):
        raise ValueError('The exact Hotel field path and argument shape changed')
    prior = pinned(runs / 'paldea-unified-za-supplied-hotel-blua-constants-01/child.log', PRIOR_SHA)
    by_path = {row['canonical_path']: row for row in prior['scoped_lua_members']}
    if len(prior['scoped_lua_members']) != len(TARGETS) or set(by_path) != set(TARGETS):
        raise ValueError('Expected precisely the same two previously admitted members')
    return by_path


def exact_field(path):
    return (path.get('status'), path.get('path_sha256'), path.get('component_count'),
            path.get('all_identifier_shaped'), path.get('hash_style_component_count')) == (
                'rooted_literal_field_path', PATH_SHA, 2, True, 1)


def accepted_single_result(prior):
    run = PRIVATE / 'runs' / SINGLE_JOB
    release = json.loads(bounded_bytes(run / 'profile.json', 64 << 10))
    earlier = pinned(run / 'child.log', SINGLE_SHA)
    rows = earlier['scoped_members']
    common = {'matched_four_arg_calls': 0, 'whole_match_sample_withheld': False,
              'prototypes_outside_accepted_operand_or_flow_bounds': 0, 'prototypes_outside_exact_direct_child_shape': 0}
    expected = [dict(common, canonical_path=path, same_compiled_member_sha256=prior[path]['decoded_sha256'],
                     exact_tagged_station_constants=count, matching_prototypes=count, prototypes_analyzed=count)
                for path, count in ((MAIN, 0), (EVENT, 1))]
    if ((release['label'], release['status'], release['exit_code']) != (SINGLE_JOB, 'passed', 0)
            or not all(release[key] is True for key in ('all_children_exited', 'lease_released'))
            or earlier['station_literal_sha256'] != sha256(LITERAL).hexdigest() or earlier['hotel_path_sha256'] != PATH_SHA
            or rows != expected):
        raise ValueError('Expected the sealed result proving a single bounded station prototype')
    return expected[1]


def accepted_fixed_call(prior):
    run = PRIVATE / 'runs' / USE_JOB
    released = json.loads(bounded_bytes(run / 'profile.json', 64 << 10))
    exact = pinned(run / 'child.log', USE_SHA)
    call = {'status': 'direct_rooted_fixed_call', 'path_sha256': STATION_PATH_SHA,
            'argument_position_1_based': 1, 'fixed_argument_count': 7}
    if ((released['label'], released['status'], released['exit_code']) != (USE_JOB, 'passed', 0)
            or not all(released[key] is True for key in ('all_children_exited', 'lease_released'))
            or exact != {'station_argument_receipt_sha256': SINGLE_SHA, 'member_sha256': prior[EVENT]['decoded_sha256'],
                         'literal_consumption': call, 'native_incoming_consumer_verified': False,
                         'bytecode_executed_or_words_emitted': False}):
        raise ValueError('Expected the exact previously verified seven-argument station call')
    return call


def single_consumption(inspected, calls):
    unsupported = {'status': 'bounded_literal_consumption_unsupported'}
    if (inspected['status'] != 'bounded_proven_uses' or inspected['witnesses_truncated']
            or inspected['unclassified_loadk_count'] != 0):
        return unsupported
    roles = inspected['use_counts']
    if roles == {'direct_static_call_argument': 1} and len(calls) == 1:
        field, position, arity = calls[0]
        if field['status'] == 'rooted_literal_field_path' and field['all_identifier_shaped']:
            return {'status': 'direct_rooted_fixed_call', 'path_sha256': field['path_sha256'],
                    'argument_position_1_based': position, 'fixed_argument_count': arity}
    for kind, status in (('field_stored', 'literal_stored_as_field_value'), ('field_store_key', 'literal_used_as_store_key'),
                         ('returned', 'literal_returned_from_fixed_register')):
        if roles == {kind: 1}:
            return {'status': status}
    return unsupported


def compare_member(payload, parser, *, single_use=False, argument_provenance=False, numeric_arguments=None, numeric_site=None):
    if (numeric_arguments is not None or numeric_site is not None) and not (single_use and argument_provenance):
        raise ValueError('The numeric comparison requires the single scoped provenance replay')
    found = report_constants(payload, parser, markers={LITERAL: MARKER})
    if found.get('lua_format') != LUA_FORMAT:
        raise ValueError('The already admitted compiled Lua format did not reproduce')
    result = {'exact_tagged_station_constants': found['exact_constant_occurrences'][MARKER],
              'matching_prototypes': found['matched_prototypes'], 'matched_four_arg_calls': 0,
              'whole_match_sample_withheld': found['sample_truncated'], 'prototypes_analyzed': 0,
              'prototypes_outside_accepted_operand_or_flow_bounds': 0,
              'prototypes_outside_exact_direct_child_shape': 0}
    if found['sample_truncated'] or not found['matched_prototypes']:
        return result
    marker = sha256(LITERAL).hexdigest()
    direct = [row for row in found['prototype_nesting_sample'] if row['depth'] == 2
              and len(row['root_to_prototype_child_ordinals']) == 1 and row['exact_marker_digest_counts'] == {marker: 1}]
    result['prototypes_outside_exact_direct_child_shape'] = found['matched_prototypes'] - len(direct)
    if not direct:
        return result
    if single_use and (len(direct) != 1 or found['matched_prototypes'] != 1):
        raise ValueError('The single sealed direct-child prototype did not reproduce')
    chunk = parser['Chunk']
    child_spans = []

    def record_own_child(span):
        if len(child_spans) <= MAX_CAPTURE_CHILDREN:
            child_spans.append(span)

    if numeric_site is None:
        _, children, _ = parse_chunk(payload, chunk, [])
    else:
        ordinal, = direct[0]['root_to_prototype_child_ordinals']
        _, children, _ = parse_chunk(payload, chunk, [], selected_child=ordinal, record_own_child=record_own_child)

    def record_numeric_site(site):
        numeric_site((*site, tuple(child_spans)))

    root_layout(payload, chunk, children, lambda _: False)

    def record(path):
        if exact_field(path):
            result['matched_four_arg_calls'] += 1

    for row in direct:
        ordinal, = row['root_to_prototype_child_ordinals']
        if not 0 <= ordinal < len(children):
            raise ValueError('An exact station literal escaped the validated root layout')
        calls = []
        sources = []

        def record_call(field, position, arity):
            if len(calls) < 2:
                calls.append((field, position, arity))

        def record_sources(field, args):
            if field.get('path_sha256') == STATION_PATH_SHA and len(sources) < 2:
                sources.append(args)

        inspected = inspect_prototype(payload, chunk, *children[ordinal], row, literal=LITERAL,
                                      record_four_argument_first_field=record,
                                      record_single_use_call=record_call if single_use else None,
                                      record_seven_argument_sources=record_sources if argument_provenance else None,
                                      exact_numeric_arguments=(STATION_PATH_SHA, numeric_arguments)
                                      if numeric_arguments is not None else None,
                                      exact_numeric_site=(STATION_PATH_SHA, record_numeric_site) if numeric_site is not None else None)
        if inspected['status'] in ('exact_prototype_outside_operand_bound', 'control_flow_outside_proven_subset'):
            result['prototypes_outside_accepted_operand_or_flow_bounds'] += 1
        else:
            result['prototypes_analyzed'] += 1
        if single_use:
            result['literal_consumption'] = single_consumption(inspected, calls)
        if argument_provenance:
            if len(sources) != 1 or len(sources[0]) != 6:
                raise ValueError('The exact seven-argument station call was absent or ambiguous')
            result['remaining_argument_provenance'] = [
                {'argument_position_1_based': position, 'provenance': kind}
                for position, kind in enumerate(sources[0], 2)]
    return result


def inspected_members(prior, *, single_use, argument_provenance, numeric_arguments=None, event_observer=None):
    reads, main_proof = prerequisites()
    if sha256(bounded_bytes(PARSER, 128 << 10)).hexdigest() != PARSER_SHA:
        raise ValueError('The existing exact compiled Lua parser changed')
    parser = runpy.run_path(str(PARSER))
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the sealed offline sources')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 25
    paths = (EVENT,) if single_use else tuple(TARGETS)
    keys = set(map(fnv, paths))
    owners = archive_members(image, stamp[0], keys, budget)
    total, result = 0, []
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for path in paths:
            expected = {key: value for key, value in prior[path].items() if key != 'inspection'}
            row, payload = read_preloaded_member(archive, path, owners[fnv(path)], reads[path], main_proof, MAX_DECODED - total)
            if payload is None or row != expected:
                raise ValueError('An exact previously admitted Lua member changed')
            total += len(payload)
            if path == EVENT and event_observer is not None:
                event_observer(payload, parser)
            result.append({'canonical_path': path, 'same_compiled_member_sha256': row['decoded_sha256'],
                           **compare_member(payload, parser, single_use=single_use, argument_provenance=argument_provenance,
                                            numeric_arguments=numeric_arguments)})
        if (set(archive.opened) != set(map(owner_name, paths))
                or archive.total_read != sum(TARGETS[path][1] for path in paths)):
            raise ValueError('The audit escaped the sealed Lua owner scope')
    if source_stamp(image) != stamp:
        raise ValueError('The private staged source changed')
    return result


def main():
    if sys.argv[1:] not in ([], ['--single-use'], ['--argument-provenance']):
        raise ValueError('Expected no arguments, --single-use or --argument-provenance')
    single_use = bool(sys.argv[1:])
    argument_provenance = sys.argv[1:] == ['--argument-provenance']
    prior = accepted_inputs()
    expected_single = accepted_single_result(prior) if single_use else None
    expected_call = accepted_fixed_call(prior) if argument_provenance else None
    result = inspected_members(prior, single_use=single_use, argument_provenance=argument_provenance)
    if single_use:
        row, = result
        consumption = row.pop('literal_consumption', None)
        sources = row.pop('remaining_argument_provenance', None)
        if row != expected_single or consumption is None:
            raise ValueError('The prior single bounded station-prototype result changed')
        if argument_provenance and (consumption != expected_call or sources is None):
            raise ValueError('The exact previously verified seven-argument station call changed')
        extra = ({'single_use_receipt_sha256': USE_SHA, 'remaining_argument_provenance': sources,
                  'registration_or_delegate_verified': False} if argument_provenance else {})
        print(json.dumps({'station_argument_receipt_sha256': SINGLE_SHA, 'member_sha256': row['same_compiled_member_sha256'],
                          'literal_consumption': consumption, **extra, 'native_incoming_consumer_verified': False,
                          'bytecode_executed_or_words_emitted': False}, indent=2), flush=True)
        return
    print(json.dumps({'station_literal_sha256': sha256(LITERAL).hexdigest(), 'hotel_path_sha256': PATH_SHA,
                      'scoped_members': result, 'native_incoming_consumer_verified': False,
                      'bytecode_executed_or_words_emitted': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
