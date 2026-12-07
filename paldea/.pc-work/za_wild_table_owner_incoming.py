"""Locate exact direct callers of the three stock-observed table reference owners."""

from argparse import ArgumentParser
from collections import Counter
import json
from time import monotonic

from build_za_hotel_host_clock import digest, require
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, cached_analyzer
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import read_profile
from za_wild_dominant_parent_incoming import POCO as POCO_PINS, admission as profile_admission, sealed
from za_wild_dominant_parent_table_boundary import CONTEXT_SHA
from za_wild_pass_owner_incoming import exact_review, iter_exact_branches


TABLE_JOB = 'paldea-unified-za-wild-dominant-parent-table-boundary-01'
TABLE_SHA = 'dbfa4a051199dc75bf64d3430559c9d4cfdcf9a3685a3b9ddfb135f931abce99'
HOST = 'ab887c7a5b97c56e8e75319e4bb6e00a4026194ab4eea1b56c096e5ab234562e'
LIBRARY = 'a90e7be9de248a67ada898b4b80227825739165c25d13db5c487a15ab17fa1a9'
STOCK = {
    'wild-spawn-handoff-01': ((975, 2365), '3c7e1bc2b0460d2896dd47c1f1da56e90fe82cb2d7ab78b379ba82f648be642d'),
    'wild-spawn-handoff-02': ((2365, 3440), '645a6eabe0a22d4c8afb5015825bb7142373ff7a6962fea4037b13f3a919eb7b'),
    'stock-wild-owner-return-01': ((1000, 1260), '60bb653b824bb5f5fb987021238b814320a59898c839173903083aa0791e9c44'),
    'stock-wild-dominant-return-01': ((1000, 1260), 'f64efa59a86f7d789ac5fb37d310b72a5bb4dd1bbe56ea45f3164bb498173662'),
}
TARGETS = {
    0x29CFDDC: ('run_1_address', '0x29cfde8', '0x29cfdf0', [11, 0, 10, 10]),
    0x29C8AE0: ('run_0_address', '0x29c8af4', None, [11, 0, 10, 10]),
    0x29CFFAC: ('run_1_address', '0x29d0150', None, [21, 1, 14, 4]),
}
REVIEW_LIMIT = 24


def admission():
    proof = released_report(TABLE_JOB, TABLE_SHA)
    refs = proof['exact_run_start_references']['reviewed_sites']
    require(proof['kind'] == 'za_wild_dominant_parent_table_boundary' and proof['context_report_sha256'] == CONTEXT_SHA,
            'The admitted relocated table witness changed')
    stock, poco = profile_admission()
    for (run, (window, expected)), histogram in zip(STOCK.items(), stock, strict=True):
        qa = json.loads(sealed(QA / run / 'receipt.json', expected, 64 << 10))
        profile = qa['profile_identity']
        require(qa['exit_code'] == 0 and qa['game_render_series_complete'] is True
                and (profile['host_sha256'], profile['library_sha256'], profile['frames'])
                == (HOST, LIBRARY, list(window))
                and read_profile(QA / run, window, allow_entry_samples=True) == histogram,
                'The exact common-library stock profile or completion scope changed')
    for run, (_, receipt_sha, _, _) in POCO_PINS.items():
        qa = json.loads(sealed(QA / run / 'receipt.json', receipt_sha, 64 << 10))
        profile = qa['profile_identity']
        require((profile['host_sha256'], profile['library_sha256']) == (HOST, LIBRARY),
                'The sealed Poco profile uses a different host or generated library')
    for target, (family, pc, store, counts) in TARGETS.items():
        expected = {'target_family': family, 'pc': pc, 'native_owner': hex(target), 'adjacent_direct_store': None}
        if store:
            expected['adjacent_direct_store'] = {'store_site': store, 'base_role_candidate': 'abi_x0_register',
                                                  'fixed_field_offset': 0}
        require([row for row in refs if row['native_owner'] == hex(target)] == [expected]
                and [hist.get(BASE + target, 0) for hist in stock] == counts
                and all(BASE + target not in hist for hist in poco.values()),
                'One of the three exact table references or its recorded entry relationship changed')
    return stock, poco


def source_counts(row, poco):
    address = BASE + int(row['source_owner_offset'], 16)
    observed = {run: hist.get(address, 0) for run, hist in poco.items()}
    covered = any(row['source_owner_stock_window_entries']) or any(observed.values())
    return {'generated_owner_observed_in_a_retained_profile': covered,
            'complete_poco_source_entries': observed if covered else dict.fromkeys(observed)}


def named_functions(native, rows):
    require(len(native.nso.syms) <= 200_000, 'The staged symbol inventory exceeded its bound')
    owners = {int(row['source_owner_offset'], 16) for row in rows}
    return {(start, size, name) for name, info, section, start, size in native.nso.syms
            if start in owners and section and info & 15 == 2 and 0 < size <= native.hi - start
            and name.isascii() and name.isprintable() and 0 < len(name) <= 240}


def partition_hits(hits, extents, seeds, target, stock, poco):
    """Count every exact match and keep one review site per observed enclosing owner."""
    cursor, active, total, unresolved, without_entries = 0, [], 0, 0, 0
    owners, sites = Counter(), {}
    profiles = (*stock, *poco.values())
    for pc, op in hits:
        total += 1
        while cursor < len(extents) and extents[cursor][0] <= pc:
            if extents[cursor][1] > pc:
                active.append(extents[cursor])
            cursor += 1
        active = [(lo, hi) for lo, hi in active if hi > pc]
        if len(active) != 1:
            unresolved += 1
            continue
        (owner, hi), = active
        if owner not in seeds or owner == target or (op == 'bl' and pc + 4 >= hi):
            unresolved += 1
            continue
        if not any(BASE + owner in profile for profile in profiles):
            without_entries += 1
            continue
        owners[owner] += 1
        if owner not in sites or (op == 'bl' and sites[owner][1] == 'b'):
            sites[owner] = (pc, op)

    def priority(owner):
        stock_windows = sum(BASE + owner in profile for profile in stock)
        poco_windows = sum(BASE + owner in profile for profile in poco.values())
        return (not (stock_windows and poco_windows), not stock_windows, -poco_windows, -stock_windows, owner)

    chosen = sorted(owners, key=priority)[:REVIEW_LIMIT]
    counts = {'exact_b_or_bl_matches': total, 'unresolved_or_self_branches': unresolved,
              'qualified_branches_without_recorded_owner_entries': without_entries,
              'qualified_branches_with_recorded_owner_entries': sum(owners.values()),
              'recorded_distinct_enclosing_owners': len(owners), 'recorded_enclosing_owners_reviewed': len(chosen)}
    return counts, owners, [sites[owner] for owner in chosen]


def probe():
    stock, poco = admission()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact Z-A 2.0.2 main changed')
    module, decoder, arm, _ = cached_analyzer()
    deadline = monotonic() + 22
    native = module('main', path, 0, 'c')
    require(native.hi - native.lo == 4 * len(native.words)
            and all(native.lo <= at < native.hi for at in TARGETS), 'An exact lookup target left its admitted text')
    regions = native.eh_frame_ranges()
    extents = sorted({(lo, hi) for lo, hi in regions if native.lo <= lo < hi <= native.hi})
    seeds = set(native.seeds())
    require(0 < len(regions) <= 350_000 and 0 < len(seeds) <= 600_000 and TARGETS.keys() <= seeds,
            'The exact original caller worklist or unwind extent changed')
    reports, owner_targets = {}, {}
    for target, (_, _, _, stock_counts) in TARGETS.items():
        hits = iter_exact_branches(native.words, native.lo, target, deadline)
        counts, owners, preview = partition_hits(hits, extents, seeds, target, stock, poco)
        result = exact_review(native, decoder, arm, stock, preview, target=target)
        rows = result['exact_worklist_source_candidates']
        require(not result['unowned_or_self_branch_matches'] and len(rows) == len(preview),
                'The recorded qualified preview did not survive exact branch and owner verification')
        symbols = named_functions(native, rows)
        for row in rows:
            owner, branch = (int(row[key], 16) for key in ('source_owner_offset', 'exact_branch_site_offset'))
            row.update(source_counts(row, poco))
            row['exact_qualified_branches_in_source_owner'] = owners[owner]
            row['exact_sized_source_symbols'] = sorted({name for start, size, name in symbols
                                                      if start == owner and branch + 4 <= start + size})
        for owner in owners:
            owner_targets.setdefault(hex(owner), []).append(hex(target))
        reports[hex(target)] = {'target_entries_in_four_stock_windows': stock_counts,
                                'target_entries_in_both_complete_poco': dict.fromkeys(poco, 0),
                                **counts, 'direct_source_owners': rows}
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and monotonic() <= deadline,
            'The original input changed or the scoped caller query timed out')
    multi = {owner: targets for owner, targets in owner_targets.items() if len(targets) > 1}
    return {'kind': 'za_wild_table_owner_incoming', 'table_boundary_report_sha256': TABLE_SHA,
            'stock_windows_order': list(STOCK), 'three_exact_target_reports': reports,
            'recorded_owners_with_branches_to_multiple_targets_count': len(multi),
            'owners_with_direct_branches_to_multiple_targets': dict(list(multi.items())[:REVIEW_LIMIT]),
            'branch_execution_or_construction_timing_verified': False, 'game_code_or_raw_values_emitted': False}


def self_test():
    row = {'source_owner_offset': '1000', 'source_owner_stock_window_entries': [0, 0, 0, 0]}
    assert source_counts(row, {'p1': {}, 't1': {}})['complete_poco_source_entries'] == {'p1': None, 't1': None}
    assert source_counts(row, {'p1': {}, 't1': {BASE + 0x1000: 1}})['complete_poco_source_entries'] == {'p1': 0, 't1': 1}
    hits = [(at, 'bl') for at in range(0x1000, 0x1080, 4)] + [(0x1120, 'bl'), (0x1210, 'bl'), (0x1300, 'bl')]
    scopes = [(0x1000, 0x1100), (0x1100, 0x1200), (0x1200, 0x1280), (0x1208, 0x1288)]
    counts, owners, preview = partition_hits(hits, scopes, {row[0] for row in scopes}, 0x2000,
                                            [{BASE + 0x1000: 2}], {'p1': {}, 't1': {}})
    assert counts['exact_b_or_bl_matches'] == 35
    assert counts['qualified_branches_without_recorded_owner_entries'] == 1 and counts['unresolved_or_self_branches'] == 2
    assert owners == {0x1000: 32} and preview == [(0x1000, 'bl')]
    print('Whole results above the legacy cap, qualified preview and unknown-coverage checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
