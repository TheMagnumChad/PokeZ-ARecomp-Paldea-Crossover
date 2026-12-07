"""Find one justified incoming entry for the verified dominant stock scheduler caller."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from time import monotonic

from build_za_hotel_host_clock import digest, require
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, cached_analyzer
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_PROFILE_BYTES, MAX_ROWS, bounded_bytes, parse_profile, read_profile
from za_poco_spawner_owner_profile import RUN as POCO
from za_wild_dominant_caller_receiver import LIVE_SHA, OWNER, SITE, TARGET
from za_wild_pass_owner_incoming import OUTDOOR_OWNER_SHA, admission as admit_baselines, exact_branches, exact_review
from za_wild_pass_owner_return import RUN as STOCK, WINDOW as STOCK_WINDOW


RECEIVER_JOB = 'paldea-unified-za-wild-dominant-caller-receiver-01'
RECEIVER_SHA = '1713e4f5abcb91bdf5a565dcc0e094abe65ec5964e83354a6134526770b34fcd'
EARLY_STOCK_HIST = 'a6727e3437e3123e18305af5d2e572628b6daac166f793ea54d22be6a6aee814'
POCO_HIST = '9cc9519726f8c4763581e548e5c6ee6432a85ead0529535f6477eec4cae0354e'
OWNER_COUNTS = [316, 125, 62]


def pinned_histogram(run, expected):
    raw = bounded_bytes(QA / run / 'fnprof.txt', MAX_PROFILE_BYTES)
    require(sha256(raw).hexdigest() == expected, 'An exact complete native histogram changed')
    rows = len(raw.splitlines())
    require(0 < rows < MAX_ROWS, 'An exact native histogram is empty or saturated')
    return parse_profile(raw, rows)


def admission():
    proof = released_report(RECEIVER_JOB, RECEIVER_SHA)
    source = proof['argument_source_shapes']
    require(proof['native_return_receipt_sha256'] == LIVE_SHA and proof['native_stock_caller_hit_count'] == 62
            and proof['window_word_count'] == 81 and proof['status'] == 'bounded_entry_prefix_provenance'
            and source['0']['status'] == 'incoming_slot_0' and source['1']['status'] == 'untyped_call_return_lane'
            and proof['fixed_receiver_base_from_entry_confirmed_in_prefix'] is False
            and proof['exact_receiver_registry_lookup_witnessed_in_prefix'] is False,
            'Expected the exact unresolved dominant incoming receiver')
    histories = admit_baselines()
    early = pinned_histogram(STOCK, EARLY_STOCK_HIST)
    require(early == read_profile(QA / STOCK, STOCK_WINDOW, allow_entry_samples=True),
            'The exact short stock observation differs from its completed profile')
    histories.append(early)
    poco = pinned_histogram(POCO, POCO_HIST)
    require([h.get(BASE + OWNER, 0) for h in histories] == OWNER_COUNTS
            and all(not poco.get(BASE + off, 0) for off in (OWNER, TARGET)),
            'The exact positive and zero caller scopes changed')
    return histories, poco


def candidate(report, poco):
    rows = report['exact_worklist_source_candidates']
    stock = [row | {'source_owner_entries_in_complete_poco': poco.get(BASE + int(row['source_owner_offset'], 16), 0)}
             for row in rows if all(row['source_owner_stock_window_entries'])]
    missing = [row for row in stock if row['source_owner_entries_in_complete_poco'] == 0]
    if len(stock) == 1:
        selected, reason = stock[0], 'unique_source_seen_in_all_stock_windows'
    elif len(missing) == 1:
        selected, reason = missing[0], 'unique_stock_source_missing_from_poco'
    else:
        selected, reason = None, 'ambiguous_stock_sources' if stock else 'no_source_seen_in_all_stock_windows'
    return {'static_exact_direct_branches': report['exact_branch_matches'],
            'unowned_or_self_branch_matches': report['unowned_or_self_branch_matches'],
            'source_candidates_seen_in_positive_stock_windows': len(stock),
            'stock_candidates_absent_in_complete_poco': len(missing), 'candidate_status': reason,
            'upstream_entry_candidate': selected}


def probe():
    histories, poco = admission()
    deadline = monotonic() + 16
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'Expected the exact private Z-A 2.0.2 native module')
    module, decoder, arm, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    require(native.lo <= min(OWNER, SITE, TARGET) and SITE + 4 <= native.hi == native.lo + 4 * len(native.words),
            'The exact stock dominance anchor is outside the declared text range')
    anchor = (SITE - native.lo) // 4
    require(exact_branches(native.words[anchor:anchor + 1], SITE, TARGET, deadline) == [(SITE, 'bl')],
            'The known live dominant-to-scheduler call changed')
    matched = exact_branches(native.words, native.lo, OWNER, deadline)
    result = candidate(exact_review(native, decoder, arm, histories, matched, target=OWNER), poco)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and monotonic() <= deadline,
            'Exact incoming branch scope changed or timed out')
    return {'kind': 'za_stock_dominant_wild_caller_incoming', 'dominant_receiver_report_sha256': RECEIVER_SHA,
            'poco_receipt_sha256': OUTDOOR_OWNER_SHA, 'poco_complete_profile_sha256': POCO_HIST,
            'dominant_stock_call_counts': OWNER_COUNTS, 'dominant_poco_call_count': 0, **result,
            'upstream_live_branch_or_typed_registration_verified': False, 'guest_words_or_operands_exported': False}


def self_test():
    one = {'source_owner_offset': '1000', 'source_owner_stock_window_entries': (3, 2, 1)}
    two = {'source_owner_offset': '2000', 'source_owner_stock_window_entries': (1, 1, 1)}
    report = {'exact_branch_matches': 2, 'unowned_or_self_branch_matches': 0, 'exact_worklist_source_candidates': [one, two]}
    assert candidate(report, {BASE + 0x2000: 3})['upstream_entry_candidate']['source_owner_offset'] == '1000'
    assert candidate(report, {})['upstream_entry_candidate'] is None
    report['exact_worklist_source_candidates'] = [two]
    assert candidate(report, {BASE + 0x2000: 3})['upstream_entry_candidate']['source_owner_entries_in_complete_poco'] == 3
    print('Only one differently scoped stock caller is nominated. Ambiguity remains explicit.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
