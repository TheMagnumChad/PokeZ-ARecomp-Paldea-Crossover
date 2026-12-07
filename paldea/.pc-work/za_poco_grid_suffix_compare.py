"""Compare the two signed suffix replays using per-branch exposures and source endpoints."""

from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
import json
import re

from build_za_hotel_host_clock import PRIVATE, require
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import bounded_bytes, load_control, profile_identity
import za_poco_grid_suffix_inline as observer


SHA = re.compile(r'[0-9a-f]{64}\Z')
LINK = 'selected_blr'


def release(job):
    path = PRIVATE / 'runs' / job
    profile = json.loads(bounded_bytes(path / 'profile.json', 16 << 10))
    require((profile['label'], profile['status'], profile['exit_code']) == (job, 'passed', 0)
            and profile['lease_released'] is profile['all_children_exited'] is True, 'Expected the exact completed and released job')
    return path


def built_identity():
    run = release(observer.BUILD_JOB)
    host = json.loads(bounded_bytes(observer.BUILD / 'receipt.json', 16 << 10))
    compiled = bounded_bytes(observer.BUILD / 'library-receipt.json', 16 << 10)
    lines = bounded_bytes(run / 'child.log', 32 << 10).splitlines()
    require(len(lines) == 2 and json.loads(lines[0]) == host
            and json.loads(lines[1])['sealed_inline_library_receipt_sha256'] == sha256(compiled).hexdigest(),
            'The retained observer host or library metadata differs from its build log')
    library = json.loads(compiled)
    require(host['kind'] == library['kind'] == observer.KIND
            and host['inline_preflight_sha256'] == library['inline_preflight_sha256'] == observer.PREFLIGHT_SHA
            and host['passed'] is host['stock_import_symbol_set_matched'] is library['original_game_files_unchanged'] is True,
            'The completed build is unrelated to this exact passive observer')
    return host['host_sha256'], library['library_sha256']


def signed_run(control_path, expected_sha, identity, sites, *, poco):
    control, pin = load_control(control_path)
    observer.check_control(control)
    name = control['label']
    release('paldea-unified-za-' + name)
    raw = bounded_bytes(observer.pre.suffix.flow.QA / name / 'receipt.json', 128 << 10)
    require(SHA.fullmatch(expected_sha) and sha256(raw).hexdigest() == expected_sha, 'The exact native suffix receipt changed')
    native = json.loads(raw)
    frames = tuple(control['function_profile']['frames'])
    require(profile_identity(native, control, pin, frames) == (observer.seed_for(control), *identity),
            'The two controls did not use the exact original copied seeds and same sealed observer')
    result = native['poco_spawner_leaf_registry' if poco else 'wild_grid_gate_stock']
    require(result['kind'] == observer.KIND and result['poco_grid_arm'] is poco and result['passed'] is True
            and result['exact_frames'] == list(frames) and result['emission_preflight_sha256'] == observer.PREFLIGHT_SHA
            and result['guest_state_reads_or_writes_performed'] is False and set(result['edge_counts']) == {row['offset'] for row in sites[:-1]}
            and (result['private_leaf_delivery_complete'] if poco else result['stock_selected_link_and_scheduler_positive']) is True,
            'The exact replay did not complete its declared authority, site set or delivery')
    require(result['owner_and_pipeline_histogram_counts']['owner'] > 0 and not result['selected_blr_count']['count_cap_reached']
            and result['selected_blr_count']['cpu_context_refusals'] == 0, 'The selected-link comparison lacks complete counts')
    require(result['sites_with_saturated_partial_counts'] == [at for at, row in result['edge_counts'].items() if row['count_cap_reached']],
            'The observed per-site saturation list changed')
    return result


def exposure(row):
    if row is None:
        return {'status': 'unbound_in_emitter', 'taken_fraction': None}
    taken, fall, cpu, capped = (row[name] for name in ('taken', 'fallthrough', 'cpu_context_refusals', 'count_cap_reached'))
    total = taken + fall + cpu
    require(all(type(n) is int and 0 <= n <= observer.CAP for n in (taken, fall, cpu)) and type(capped) is bool
            and total <= observer.CAP and (not capped or total == observer.CAP), 'Invalid bounded branch count')
    status = 'cpu_context_refusal' if cpu else 'saturated_partial' if capped else 'unvisited' if not total else 'complete_visited'
    return {'status': status, 'taken': taken, 'fallthrough': fall,
            'taken_fraction': [taken, total] if status == 'complete_visited' else None}


def rate(site, direction):
    count, total = site['taken_fraction']
    return Fraction(count if direction == 'taken' else total - count, total)


def compare(original_edges, expected_unbound, stock, poco):
    sites, ranked, missing, other_direction_differences = {}, [], [], []
    for row in original_edges:
        at = row['offset']
        s, p = exposure(stock.get(at)), exposure(poco.get(at))
        require((at in expected_unbound) == (s['status'] == 'unbound_in_emitter') == (p['status'] == 'unbound_in_emitter'),
                'The original edge coverage changed')
        sites[at] = {'stock': s, 'poco': p}
        eligible = [edge for edge in ('taken', 'fallthrough') if LINK in row[f'{edge}_possible_endpoints']]
        if s['taken_fraction'] is None or p['taken_fraction'] is None:
            if eligible and s['taken_fraction'] is not None and p['status'] == 'unvisited':
                missing.append(at)
            continue
        if len(eligible) != 1:
            if rate(s, 'taken') != rate(p, 'taken'):
                other_direction_differences.append(at)
            continue
        edge, = eligible
        stock_rate, poco_rate = rate(s, edge), rate(p, edge)
        gap = stock_rate - poco_rate
        if gap <= 0:
            continue
        other = 'taken' if edge == 'fallthrough' else 'fallthrough'
        candidate = {'site': at, 'original_branch': row['kind'], 'selected_link_reachable_edge': edge,
                     'eligible_edge_destination': row[f'{edge}_block'], 'other_edge_destination': row[f'{other}_block'],
                     'other_edge_endpoints': row[f'{other}_possible_endpoints'],
                     'stock_fraction': [stock_rate.numerator, stock_rate.denominator], 'poco_fraction': [poco_rate.numerator, poco_rate.denominator],
                     'stock_minus_poco_fraction': [gap.numerator, gap.denominator],
                     'eligible_edge_absent_at_visited_poco_site': poco_rate == 0}
        support = min(sum(s[name] for name in ('taken', 'fallthrough')), sum(p[name] for name in ('taken', 'fallthrough')))
        ranked.append((poco_rate == 0, gap, support, int(at, 16), candidate))
    ranked.sort(key=lambda entry: (-entry[0], -entry[1], -entry[2], entry[3]))
    return {'per_branch_exposures': sites, 'ranked_only_link_reachable_edge_deficits': [entry[-1] for entry in ranked],
            'stock_visited_link_reachable_sites_unvisited_in_poco': missing,
            'paired_direction_differences_without_one_link_reachable_arm': other_direction_differences,
            'ordering_proves_earliest_dynamic_divergence_or_writer': False}


def probe(poco_sha, stock_sha):
    proof = observer.admission()
    identity = built_identity()
    sites = proof['ordered_marked_sites']
    poco = signed_run(observer.CONTROL_PATH, poco_sha, identity, sites, poco=True)
    stock = signed_run(observer.STOCK_CONTROL_PATH, stock_sha, identity, sites, poco=False)
    original = released_report(observer.pre.SOURCE_JOB, observer.pre.SOURCE_SHA)['suffix']['original_conditional_edges']
    unbound = proof['unbound_original_edge_pairs']
    require(stock['unbound_original_edge_pairs'] == poco['unbound_original_edge_pairs'] == unbound,
            'The signed pair used different unbound original branches')
    late = hex(observer.pre.LATE)
    return {'kind': 'za_signed_native_field_suffix_pair_comparison', 'poco_receipt_sha256': poco_sha, 'stock_receipt_sha256': stock_sha,
            'exact_same_observer_for_both_arms': True, 'original_unbound_branch_sites': unbound,
            **compare(original, set(unbound), stock['edge_counts'], poco['edge_counts']),
            'later_cut_branch': {'stock': exposure(stock['edge_counts'][late]), 'poco': exposure(poco['edge_counts'][late])},
            'selected_blr_and_pipeline_counts': {name: {'selected_blr': result['selected_blr_count']['qualified_entries'],
                    **result['owner_and_pipeline_histogram_counts']} for name, result in (('stock', stock), ('poco', poco))},
            'same_invocation_lineage_between_branch_and_blr_proved': False}


def self_test():
    def row(at):
        return {'offset': at, 'kind': 'cbz', 'taken_block': '0x100', 'fallthrough_block': '0x104',
                'taken_possible_endpoints': ['selected_blr'], 'fallthrough_possible_endpoints': ['normal_return']}

    def seen(taken, fall, *, capped=False):
        return {'taken': taken, 'fallthrough': fall, 'cpu_context_refusals': 0, 'count_cap_reached': capped}

    original = [row(hex(at)) for at in range(6)]
    stock = {'0x0': seen(300, 300), '0x1': seen(60, 240), '0x2': seen(30, 270), '0x3': seen(60, 240), '0x4': seen(0, 4096, capped=True)}
    poco = {'0x0': seen(30, 30), '0x1': seen(0, 60), '0x2': seen(3, 57), '0x3': seen(0, 0), '0x4': seen(0, 50)}
    result = compare(original, {'0x5'}, stock, poco)
    assert [entry['site'] for entry in result['ranked_only_link_reachable_edge_deficits']] == ['0x1', '0x2']
    assert result['ranked_only_link_reachable_edge_deficits'][0]['stock_minus_poco_fraction'] == [1, 5]
    assert result['stock_visited_link_reachable_sites_unvisited_in_poco'] == ['0x3']
    assert [result['per_branch_exposures'][at]['stock']['status'] for at in ('0x4', '0x5')] == ['saturated_partial', 'unbound_in_emitter']


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--poco-sha')
    cli.add_argument('--stock-sha')
    cli.add_argument('--self-test', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        self_test()
    elif all(value and SHA.fullmatch(value) for value in (args.poco_sha, args.stock_sha)):
        print(json.dumps(probe(args.poco_sha, args.stock_sha), sort_keys=True), flush=True)
    else:
        cli.error('Use the two exact lowercase SHA-256 hashes of the released native receipts')
