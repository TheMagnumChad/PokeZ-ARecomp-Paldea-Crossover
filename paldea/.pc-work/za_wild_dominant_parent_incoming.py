"""Check exact incoming references to the stock-only dominant field parent."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from time import monotonic

from build_za_hotel_host_clock import digest, require
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, cached_analyzer
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, MAX_PROFILE_BYTES, bounded_bytes, parse_profile
from za_native_trace_packs import PRIVATE
from za_poco_spawner_owner_profile import WINDOW, observed
from za_wild_dominant_caller_incoming import EARLY_STOCK_HIST, POCO_HIST, STOCK as EARLY_STOCK_RUN, pinned_histogram
from za_wild_dominant_caller_return import HISTOGRAM_SHA, RUN as RETURN_RUN
from za_wild_pass_owner_incoming import OUTDOOR_OWNER_SHA, exact_branches, exact_review
from za_wild_pass_owner_registration import STOCK_PROFILES


RETURN_JOB = 'paldea-unified-za-stock-wild-dominant-return-verify-01'
RETURN_SHA = '31e33a51d136621fe9f3360ee71df8dcc6f830f3a6ab8cd2f05f2948673f84dc'
PARENT, SITE = 0x29C7DF0, 0x29C8090
CHAIN = (PARENT, 0x6AD118, 0x424E7C, 0x92228)
STOCK_COUNTS = [3900, 3259, 721, 732]
POCO = {
    'poco-area-outdoor-owner-01': ('p1_poco', OUTDOOR_OWNER_SHA, POCO_HIST,
                                 'a35745e748067ad76471d34941a73e278ce466ec46aab840fe4085203bdc7caf'),
    'poco-stock-field-id-01': ('t1', 'cde7a7609637c4b7c5d33c0b3b5b92dab60fc57cf18a5004aab500c225fc8303',
                              'd592cffcb4309e2c57e277bf57c433db87376489a574dd9f3959b529b184206f',
                              '6f60ddb6acb0dccc3d193ba9e75fde1eb8e235f553c605d89be8e0bee252482e'),
}


def sealed(path, expected, bound):
    raw = bounded_bytes(path, bound)
    require(sha256(raw).hexdigest() == expected, 'A retained native profile input changed')
    return raw


def poco_counts(run, pin):
    area, receipt_sha, hist_sha, log_sha = pin
    label = f'paldea-unified-za-{run}'
    folder = QA / run
    job = json.loads(bounded_bytes(PRIVATE / 'runs' / label / 'profile.json', 16 << 10))
    qa = json.loads(sealed(folder / 'receipt.json', receipt_sha, 64 << 10))
    prop = qa['poco_owner_profile']
    scene = qa['poco_terrain_scene']
    require((job['label'], job['status'], job['exit_code'], job['all_children_exited'], job['lease_released'])
            == (label, 'passed', 0, True, True)
            and qa['exit_code'] == 0 and qa['game_render_series_complete'] is True
            and qa['global_input_or_desktop_switch'] is False and scene['area'] == area
            and qa['profile_identity']['frames'] == list(WINDOW)
            and not qa['profile_identity']['x0_entries']
            and prop['stock_profile_scope_and_matched_delivery_verified'] is True,
            'Expected the exact accepted complete Poco profile and area identity')
    if area == 't1':
        require(scene['original_area_registry_used'] is True and scene['active_scene_digest_covered'] is True,
                'The original registry and exact t1 scene delivery changed')
    log = sealed(folder / 'game.log', log_sha, MAX_LOG_BYTES).decode('utf-8', errors='replace')
    histogram = sealed(folder / 'fnprof.txt', hist_sha, MAX_PROFILE_BYTES)
    counts = observed(log, folder / 'fnprof.txt', histogram)
    require(all(prop[key] == value for key, value in counts.items()), 'The complete profile no longer matches its receipt')
    pinned = parse_profile(histogram, len(histogram.splitlines()))
    require(all(BASE + entry not in pinned for entry in CHAIN), 'One admitted Poco field parent/child count changed')
    return pinned


def admission():
    prior = released_report(RETURN_JOB, RETURN_SHA)
    row, = (row for row in prior['returns_with_source_extent_and_worklist']
            if row['return_module_offset'] == f'{SITE + 4:x}')
    require(prior['kind'] == 'za_stock_dominant_wild_caller_live_return'
            and prior['all_retained_returns_normalized'] is True and prior['exact_scheduler_caller_entries'] == 63
            and prior['poco_profile_receipt_sha256'] == OUTDOOR_OWNER_SHA
            and (row['source_owner_module_offset'], row['stock_native_samples'], row['call_form_at_return_minus_four'])
            == (f'{PARENT:x}', 36, 'indirect_link_site')
            and row['enclosing_entry_counts_in_retained_stock_windows_and_this_run'] == STOCK_COUNTS,
            'Expected the exact 36 sampled stock calls from the dominant indirect parent')
    stock = [pinned_histogram(run, values[3]) for run, values in STOCK_PROFILES.items()]
    stock.extend((pinned_histogram(EARLY_STOCK_RUN, EARLY_STOCK_HIST), pinned_histogram(RETURN_RUN, HISTOGRAM_SHA)))
    require([hist.get(BASE + PARENT, 0) for hist in stock] == STOCK_COUNTS, 'The positive stock parent counts changed')
    return stock, {run: poco_counts(run, pin) for run, pin in POCO.items()}


def exact_registration(native):
    meta = native.nso
    require(len(meta.syms) <= 200_000 and len(meta.relocs) <= 800_000,
            'The original parent registration metadata exceeds the bounded inventory')
    segments = (meta.rodata, meta.data)
    pointers = [address for address, kind, symbol, target in meta.relocs
                if (kind, symbol, target) == (1027, 0, PARENT) and address % 8 == 0
                and any(lo <= address <= lo + width - 8 for lo, width in segments)]
    require(len(pointers) <= 8 and len(set(pointers)) == len(pointers), 'The exact parent pointer scope is ambiguous')
    names = {name for name, info, section, start, size in meta.syms
             if name and info & 15 == 2 and section and start == PARENT and 0 < size <= native.hi - PARENT}
    tables = {(name, (address - start) // 8) for name, info, section, start, size in meta.syms
              if pointers and name.startswith('_ZTV') and info & 15 == 1 and section and size >= 8 and start % 8 == 0
              for address in pointers if start <= address <= start + size - 8
              and any(lo <= start and start + size <= lo + width for lo, width in segments)}
    return {'exact_sized_function_symbol_count': len(names), 'exact_initialized_relative_references': len(pointers),
            'typed_vtable_slot_candidates': [{'symbol_sha256': sha256(name.encode()).hexdigest(), 'slot': slot}
                                             for name, slot in sorted(tables)]}


def classify(report, histories):
    candidates = []
    for row in report['exact_worklist_source_candidates']:
        address = BASE + int(row['source_owner_offset'], 16)
        counts = {run: profile.get(address, 0) for run, profile in histories.items()}
        candidates.append(row | {'complete_poco_source_counts': counts})
    positive = [row for row in candidates if all(row['source_owner_stock_window_entries'])]
    shared = [row for row in positive if all(row['complete_poco_source_counts'].values())]
    return {'exact_inbound_branch_count': report['exact_branch_matches'],
            'unowned_or_self_branch_count': report['unowned_or_self_branch_matches'],
            'bounded_source_candidates': candidates, 'positive_source_in_all_stock_windows_count': len(positive),
            'positive_source_in_both_poco_variants_count': len(shared),
            'shared_in_caller_gate_candidate': shared[0] if len(shared) == 1 else None}


def probe():
    stock, histories = admission()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact private Z-A 2.0.2 program changed')
    deadline = monotonic() + 17
    module, decoder, arm, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    regions = native.eh_frame_ranges()
    require(0 < len(regions) <= 350_000 and native.lo <= PARENT <= SITE < SITE + 4 <= native.hi
            and native.hi - native.lo == 4 * len(native.words)
            and {lo for lo, hi in regions if lo <= SITE < SITE + 4 < hi} == {PARENT},
            'The exact stock indirect caller owner changed')
    call, = decoder.disasm(native.image[SITE:SITE + 4], SITE)
    require(call.mnemonic == 'blr', 'The exact proved indirect link is no longer BLR')
    hits = exact_branches(native.words, native.lo, PARENT, deadline)
    result = classify(exact_review(native, decoder, arm, stock, hits, target=PARENT), histories)
    registration = exact_registration(native)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and monotonic() <= deadline,
            'The source changed or exact incoming comparison exceeded the time bound')
    return {'kind': 'za_wild_dominant_parent_incoming', 'stock_return_report_sha256': RETURN_SHA,
            'parent_offset': f'{PARENT:x}', 'stock_parent_entries': STOCK_COUNTS,
            'complete_poco_parent_entries': {run: hist.get(BASE + PARENT, 0) for run, hist in histories.items()},
            'registration_metadata': registration, **result, 'runtime_inbound_branch_verified': False,
            'game_code_or_guest_values_emitted': False}


def self_test():
    source = {'source_owner_offset': '1000', 'source_owner_stock_window_entries': [9, 2, 3, 4]}
    report = {'exact_branch_matches': 1, 'unowned_or_self_branch_matches': 0, 'exact_worklist_source_candidates': [source]}
    assert classify(report, {'p1': {}, 't1': {BASE + 0x1000: 4}})['shared_in_caller_gate_candidate'] is None
    both = {'p1': {BASE + 0x1000: 1}, 't1': {BASE + 0x1000: 4}}
    assert classify(report, both)['shared_in_caller_gate_candidate']['complete_poco_source_counts'] == {'p1': 1, 't1': 4}
    print('Complete two-Poco source overlap and single-variant refusal synthetic checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
