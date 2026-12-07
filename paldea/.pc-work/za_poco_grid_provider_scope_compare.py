"""Compare the signed same-invocation provider cohorts without guest values."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from build_za_hotel_host_clock import require
from za_native_station_profile_diff import bounded_bytes, load_control, profile_identity
from za_poco_grid_suffix_compare import SHA, release
import za_poco_grid_provider_scope as observer


def build_identity():
    job = release(observer.BUILD_JOB)
    host = json.loads(bounded_bytes(observer.BUILD / 'receipt.json', 16 << 10))
    raw = bounded_bytes(observer.BUILD / 'library-receipt.json', 16 << 10)
    library = json.loads(raw)
    lines = bounded_bytes(job / 'child.log', 32 << 10).splitlines()
    chunks = observer.multi.stamped_chunks(library['marked_original_chunks'])
    require(len(lines) == 2 and json.loads(lines[0]) == host
            and json.loads(lines[1])['sealed_inline_library_receipt_sha256'] == sha256(raw).hexdigest()
            and host['kind'] == library['kind'] == observer.KIND
            and host['inline_preflight_sha256'] == library['inline_preflight_sha256'] == observer.PREFLIGHT_SHA
            and library['unchanged_object_pairs'] == observer.inline.builder.STEMS - 1 - len(chunks)
            and host['passed'] is library['entry_timestamp_only'] is library['original_game_files_unchanged'] is True,
            'Expected the exact released two-owner observer build metadata')
    return host['host_sha256'], library['library_sha256']


def signed_run(control_path, expected, identity, *, poco):
    control, digest = load_control(control_path)
    observer.check_control(control)
    release('paldea-unified-za-' + control['label'])
    raw = bounded_bytes(observer.pre.flow.QA / control['label'] / 'receipt.json', 128 << 10)
    require(SHA.fullmatch(expected) and sha256(raw).hexdigest() == expected, 'The exact released native receipt changed')
    native = json.loads(raw)
    window = tuple(control['function_profile']['frames'])
    require(profile_identity(native, control, digest, window) == (observer.seed_for(control), *identity),
            'The signed scope cohort used the wrong seed or observer')
    proof = native['poco_spawner_leaf_registry' if poco else 'wild_grid_gate_stock']
    require(proof['kind'] == observer.KIND and proof['poco_grid_arm'] is poco and proof['passed'] is True
            and proof['exact_frames'] == list(window) and proof['emission_preflight_sha256'] == observer.PREFLIGHT_SHA
            and proof['guest_addresses_or_original_values_emitted'] is proof['guest_memory_rereads_or_writes_performed'] is False
            and (proof['private_leaf_delivery_complete'] if poco else proof['stock_joined_dispatch_and_scheduler_positive']) is True,
            'The exact original provider-scope control did not finish or preserve its required delivery')
    return proof


def summarize(result):
    scope = result['scope']
    cohorts = scope['cohorts']
    qualified = sum(row['count'] for row in cohorts)
    require(0 < qualified == scope['normal_balanced_scopes'] <= scope['owner_scope_entries'] <= observer.CAP,
            'The signed provider-scope cohorts do not reconcile')

    def count(**wanted):
        return sum(row['count'] for row in cohorts if all(row[key] == value for key, value in wanted.items()))

    same_nonzero = {'provider': 'nonzero', 'helper_input_compared_with_provider_adjustment': 'equal'}
    return {'joined_normal_invocations': qualified, 'shown_evidence_covers_all_profiled_owner_invocations': result['all_in_window_invocations_balanced'],
            'unjoined_or_refused': {key: scope[key] for key in ('refused_scopes', 'overlapping_owner_entries', 'owner_scopes_open_at_close',
                                'owner_events_outside_scope', 'cpu_context_refusals', 'unbracketed_helper_field_hits')},
            'provider_materialized': {value: count(provider=value) for value in ('unvisited', 'zero', 'nonzero')},
            'helper_path': {value: count(protected_field=value) for value in ('helper_not_called', 'helper_without_test', 'zero', 'nonzero')},
            'matched_nonzero_provider_input_field': {value: count(**same_nonzero, protected_field=value)
                                                     for value in ('helper_without_test', 'zero', 'nonzero')},
            'matched_nonzero_provider_input_with_nonzero_field': {
                'return_zero': count(**same_nonzero, protected_field='nonzero', normal_helper_return='zero'),
                'return_nonzero': count(**same_nonzero, protected_field='nonzero', normal_helper_return='nonzero'),
                'selected_blr': count(**same_nonzero, protected_field='nonzero', selected_blr=True)},
            'aggregate_same_invocation_cohorts': cohorts, 'native_profile_entries': result['native_profile_entries']}


def compare(stock, poco):
    arms = {'stock': summarize(stock), 'poco': summarize(poco)}
    s, p = arms['stock'], arms['poco']
    s_field, p_field = (arm['matched_nonzero_provider_input_field'] for arm in (s, p))
    if s_field['nonzero'] and p_field['zero'] and not p_field['nonzero']:
        relation = 'adjusted_nonzero_provider_reached_in_both_poco_protected_field_zero_in_tested_matched_invocations'
    elif s['provider_materialized']['nonzero'] and p['provider_materialized']['zero'] and not p['provider_materialized']['nonzero']:
        relation = 'poco_materialized_provider_is_zero_in_observed_invocations'
    elif s_field['nonzero'] and p_field['nonzero'] and p['matched_nonzero_provider_input_with_nonzero_field']['return_zero']:
        relation = 'nonnull_poco_field_reached_with_zero_helper_result_in_observed_invocations'
    else:
        relation = 'no_unique_missing_provider_or_field_in_joined_samples'
    return {'arms': arms, 'strongest_joined_provider_observation': relation,
            'helper_not_called_or_not_tested_counts_are_separate_from_refused_scopes': True,
            'named_initializer_or_sufficient_integration_change_verified': False}


def probe(poco_sha, stock_sha):
    observer.admission()
    identity = build_identity()
    return {'kind': 'za_signed_native_same_invocation_provider_comparison', 'poco_receipt_sha256': poco_sha, 'stock_receipt_sha256': stock_sha,
            'emission_preflight_sha256': observer.PREFLIGHT_SHA, **compare(
                signed_run(observer.STOCK_CONTROL_PATH, stock_sha, identity, poco=False),
                signed_run(observer.CONTROL_PATH, poco_sha, identity, poco=True))}


def self_test():
    def result(cell, returned, link):
        return {'all_in_window_invocations_balanced': False, 'native_profile_entries': {}, 'scope': {
            'normal_balanced_scopes': 1, 'owner_scope_entries': 2, 'refused_scopes': 1, 'overlapping_owner_entries': 0,
            'owner_scopes_open_at_close': 0, 'owner_events_outside_scope': 0, 'cpu_context_refusals': 0, 'unbracketed_helper_field_hits': 0,
            'cohorts': [{'provider': 'nonzero', 'protected_field': cell, 'normal_helper_return': returned, 'selected_blr': link,
                         'helper_input_compared_with_provider_adjustment': 'equal', 'count': 1}]}}
    stock, poco = result('nonzero', 'nonzero', True), result('zero', 'zero', False)
    measured = compare(stock, poco)
    assert measured['strongest_joined_provider_observation'].startswith('adjusted_nonzero_provider')
    assert measured['arms']['poco']['unjoined_or_refused']['refused_scopes'] == 1
    assert compare(stock, result('helper_without_test', 'zero', False))['strongest_joined_provider_observation'].startswith('no_unique')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--poco-sha')
    parser.add_argument('--stock-sha')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif all(pin and SHA.fullmatch(pin) for pin in (args.poco_sha, args.stock_sha)):
        print(json.dumps(probe(args.poco_sha, args.stock_sha), sort_keys=True), flush=True)
    else:
        parser.error('Supply both lowercase hashes of the released native receipts')
