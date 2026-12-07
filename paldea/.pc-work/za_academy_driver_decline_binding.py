"""Anchor one visible Driver decline reply to its exact original typed label use."""

from hashlib import sha256
import json

from add_delibitite_messages import labels, message
from violet_mother_script_registration import parse_chunk
from za_academy_driver_authored_replies import LAYER, PREFLIGHT_JOB, PREFLIGHT_SHA, TABLE, TEXT
from za_academy_driver_choice_presenter import MAX_CONSTANTS, MAX_WORDS
from za_academy_driver_decline_profile import QA, RUNS, checked_registry
from za_academy_driver_taxi_handler import CHILD, EVENT
from za_academy_independent_scene import ACTOR_DRIVER_REPLIES_RUN
from za_academy_talk_script_binding import project_preloaded_labels
from za_native_hotel_blua_marker_uses import CALL, decode, inspect_prototype
from za_native_hotel_elevator_2f_marker import BYEBYE_USES_JOB, BYEBYE_USES_SHA, require_byebye_uses
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import bounded_bytes
from za_paldea_world_qa import sealed_receipt


RUN = RUNS[1]
HISTORY = ('68333ffcdd5ddcf35c4802dc5cd5ae13ccda6f6cee67ece79f85ac819fb1792b',
           '5646c6cbe11e96ac6dd7a853752aea5435d3e9061d6e69e6bbf4bb78056ee617',
           '977ebf3ec63f6084839222036803d516bb6a66672012efbaeb6173e07fd3e42f', 1413,
           {4850: 'a20552168cb27ea0e63658d01ea3a7ceefd6f29cec369970ea81b336d6e75615',
            5050: '0a231d11a8716d20491bf3a6ea80fef5c0cfc30ee1db03a3ca5a9b589fc06871'})
COMPARE = 'paldea-unified-za-academy-driver-decline-compare-01'
COMPARE_SHA = 'b740fdb466e73a1c76cb56c78c2c7c5ada4f37747779004797bdeb31451c6f28'
REPLY = 'Until next time, then!\0'
EXACT = 'msg_taxi_01_stop_03'
ROLE = 'observed_taxi_decline_reply'


def identify_reply(table, text, count):
    if count != 141:
        raise ValueError('Expected exactly the original rows preserved in the taxi bank')
    matches = [(i, label) for i, (label, _) in enumerate(labels(table)[:count]) if message(text, i)[0] == REPLY]
    if matches != [(109, EXACT)]:
        raise ValueError('The visible stock reply no longer resolves to its one verified original label')
    return EXACT.encode('ascii')


def exact_literal():
    prior = released_report(PREFLIGHT_JOB, PREFLIGHT_SHA)
    resources = []
    for path in (TABLE, TEXT):
        expected = prior['files'][path]
        raw = bounded_bytes(QA / ACTOR_DRIVER_REPLIES_RUN / 'data' / LAYER / path, expected['size'])
        if (len(raw), sha256(raw).hexdigest()) != (expected['size'], expected['sha256']):
            raise ValueError('The exact released taxi message pair changed')
        resources.append(raw)
    return identify_reply(*resources, prior['original_message_rows_preserved'])


def inspect_owner(payload, chunk, witness, literal, station_text_path):
    route = tuple(witness['root_to_prototype_child_ordinals'])
    if route not in ((CHILD,), (CHILD, 0), (CHILD, 1), (CHILD, 2)):
        return {'status': 'literal_unique_outside_established_taxi_prototype_family', 'constant_owner_route': route}
    descendants = []
    summary, children, _ = parse_chunk(payload, chunk, [], selected_child=CHILD, record_own_child=descendants.append)
    if summary['stats']['prototypes'] != 7388 or len(descendants) != 3 or CHILD >= len(children):
        raise ValueError('The already verified stock Taxi family changed')
    start, stop = children[CHILD] if len(route) == 1 else descendants[route[1]][:2]
    bodies, calls = [], []

    def capture(words, *_):
        bodies.append(words)

    def call(_, site, field, position, arity):
        if len(calls) < 4:
            op, _, _, argc, results, _ = decode(bodies[0][site])
            if op != CALL or argc != arity + 1 or not results:
                raise ValueError('The rooted reply call shape did not reproduce')
            calls.append({'path_sha256': field.get('path_sha256'), 'literal_argument_position': position,
                          'fixed_argument_count': arity, 'fixed_result_count': results - 1,
                          'matches_known_station_message_call_path': field.get('path_sha256') == station_text_path})

    own = inspect_prototype(payload, chunk, start, stop, witness, literal=literal, exact_literal_site=capture,
                            record_exact_literal_call=call, operand_limits=(MAX_WORDS, MAX_CONSTANTS))
    unique = calls if len(calls) == 1 and calls[0]['path_sha256'] and not own.get('witnesses_truncated') else []
    return {'status': own['status'], 'expected_taxi_family_route': route,
            'exact_ordinary_load_count': own.get('exact_loadk_count'), 'proved_use_role_counts': own.get('use_counts', {}),
            'unique_rooted_message_arguments': unique, 'presenter_or_choice_callback_verified': False}


def main():
    compare = released_report(COMPARE, COMPARE_SHA)
    if (compare['reviewed_decline_and_hold_verified'] is not True or compare['same_stock_build_and_signed_save'] is not True
            or compare['confirm_only_entries'] != 836 or compare['native_presenter_or_callback_identified'] is not False):
        raise ValueError('Expected the exact matched A-only native decline witness')
    checked_registry(sealed_receipt(RUN, HISTORY[1]))
    literal = exact_literal()
    station = released_report(BYEBYE_USES_JOB, BYEBYE_USES_SHA)
    require_byebye_uses(station)
    group, = station['bounded_usage']['rooted_call_path_groups']
    projections = {}

    def project(path, payload, parser, report):
        count = report['exact_constant_occurrences'][ROLE]
        if path == EVENT and count == report['matched_prototypes'] == 1 and not report['sample_truncated']:
            witness, = report['prototype_nesting_sample']
            projections[path] = inspect_owner(payload, parser['Chunk'], witness, literal, group['path_sha256'])

    reports = project_preloaded_labels(RUN, HISTORY, 4850, {literal: ROLE}, inspect_match=project)
    print(json.dumps({'decline_comparison_sha256': COMPARE_SHA, 'exact_reply_label': EXACT, 'zero_based_bank_row': 109,
                      'members': {path: {'exact_tagged_constants': row['exact_constant_occurrences'][ROLE],
                                         'matching_prototypes': row['matched_prototypes']} for path, row in reports.items()},
                      'exact_event_owner_projection': projections.get(EVENT),
                      'choice_result_or_travel_dispatch_verified': False, 'code_or_asset_payload_emitted': False},
                     allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
