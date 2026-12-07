"""Attribute only the original scheduler entry returns in a short stock Continue."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json

from build_za_hotel_host_clock import STOCK, STOCK_RECEIPT_SHA, digest, require
from verify_violet_academy_walk_runtime import completed_run
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, X0
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, MAX_ROWS, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_wild_load_stack import SEED


RUN = 'stock-wild-owner-return-01'
JOB = f'paldea-unified-za-{RUN}'
WINDOW, CAPTURES, STOP = (1000, 1260), (1270,), 1300
OWNER, PASS, PASS_SITE = 0x424E7C, 0x92228, 0x425288
ENTRIES = [f'{BASE + offset:010x}' for offset in (OWNER, PASS)]
STOCK_WINDOW_RUN = 'wild-spawn-handoff-01'
STOCK_WINDOW_LOG_SHA = '40020d73c85209aaaf37372b356ed5d081163146cae13c0dd08393dee8c4b097'
STOCK_WINDOW_CONTROL_SHA = '4d174a53f99711e616b2bcda1b1d956a6c0324e2b0ee2890749ff86382af012e'
STATIC_JOB = 'paldea-unified-za-wild-pass-owner-incoming-01'
STATIC_SHA = 'c76532a1aa176be9a38fabe94e354f4cfe92caccfe77eab96fe8c04c21789524'
CANDIDATES = ((0x424C50, 0x424CD8, (176, 142)), (0x66B3C8, 0x66B7B8, (0, 0)),
              (0x6AD118, 0x6AD258, (316, 125)), (0xDC621C, 0xDC6274, (44, 36)))
MAX_SAMPLES = 1024


def authored_control():
    existing, pin = load_control(WORK / f'unified-za-{STOCK_WINDOW_RUN}.json')
    control, control_sha = load_control(WORK / f'unified-za-{RUN}.json')
    require(pin == STOCK_WINDOW_CONTROL_SHA and existing['input'].split(',')[0] == '900:A:10'
            and existing['qa_save_seed'] == 'stock-wild-target-01', 'The original matched stock control changed')
    expected = existing | {'label': RUN, 'stop_frame': STOP, 'capture_frames': list(CAPTURES), 'input': '900:A:10',
                           'function_profile': {'frames': list(WINDOW), 'entries': ENTRIES}}
    require(control == expected, 'Expected only the original Continue input and the exact two observed targets')
    return control, control_sha


def admission():
    authored_control()
    prior = released_report(STATIC_JOB, STATIC_SHA)
    expected = [{'source_owner_offset': f'{owner:x}', 'exact_branch_site_offset': f'{site:x}',
                 'branch_type': 'direct_call', 'source_owner_stock_window_entries': list(counts)}
                for owner, site, counts in CANDIDATES]
    require(prior['stock_main_sha256'] == STOCK_MAIN_SHA and prior['exact_branch_matches'] == 4
            and prior['unowned_or_self_branch_matches'] == 0 and prior['candidates_entered_in_both_stock_windows'] == 3
            and prior['exact_worklist_source_candidates'] == expected, 'The exact static incoming candidates changed')
    raw = bounded_bytes(QA / STOCK_WINDOW_RUN / 'game.log', MAX_LOG_BYTES)
    require(sha256(raw).hexdigest() == STOCK_WINDOW_LOG_SHA, 'The prior native window evidence changed')
    witnessed = sum(int(sample[2], 16) == BASE + PASS and WINDOW[0] <= int(sample[1]) <= WINDOW[1]
                    and int(sample[4], 16) == BASE + PASS_SITE + 4
                    for line in raw.decode('utf-8').splitlines() if (sample := X0.fullmatch(line)))
    require(witnessed == 35, 'The short stock Continue no longer has its exact 35 original pass call witnesses')


def observe(log, histogram):
    require(len(histogram) < MAX_ROWS, 'The stock profiler reached its address capacity')
    checked = {BASE + OWNER, BASE + PASS}
    samples = Counter()
    owner_returns, pass_returns = Counter(), Counter()
    for line in log.splitlines():
        if not line.startswith('[x0]'):
            continue
        sample = X0.fullmatch(line)
        require(sample is not None, 'Malformed exact stock scheduler sample')
        frame, target, return_address = int(sample[1]), int(sample[2], 16), int(sample[4], 16)
        require(WINDOW[0] <= frame <= WINDOW[1] and target in checked and return_address % 4 == 0
                and sum(samples.values()) < MAX_SAMPLES, 'Unexpected scheduler sample target, scope or count')
        samples[target] += 1
        returns = owner_returns if target == BASE + OWNER else pass_returns
        returns[return_address - BASE] += 1
    require(all(samples[entry] == histogram.get(entry, 0) for entry in checked),
            'The exact scheduler return trace does not cover the complete function histogram')
    attributed = [{'source_owner_offset': f'{owner:x}', 'known_return_offset': f'{site + 4:x}',
                   'native_return_count': owner_returns[site + 4]}
                  for owner, site, _ in CANDIDATES if owner_returns[site + 4]]
    attributed_count = sum(row['native_return_count'] for row in attributed)
    matched_pass = pass_returns[PASS_SITE + 4]
    unclassified = samples[BASE + OWNER] - attributed_count
    return {'stock_owner_entries': samples[BASE + OWNER], 'stock_pass_entries': samples[BASE + PASS],
            'exact_owner_to_pass_return_count': matched_pass, 'known_incoming_native_returns': attributed,
            'unattributed_scheduler_return_count': unclassified,
            'unique_original_live_incoming_return': attributed[0] if len(attributed) == 1 and not unclassified else None,
            'exact_downstream_pass_return_observed': matched_pass > 0,
            'native_registration_or_runtime_operand_role_verified': False}


def verify():
    admission()
    control, control_sha = authored_control()
    run = QA / RUN
    completed_run(run, JOB, CAPTURES)
    stock = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(stock).hexdigest() == STOCK_RECEIPT_SHA, 'The sealed stock host build changed')
    stock = json.loads(stock)
    raw = bounded_bytes(run / 'receipt.json', 64 << 10)
    receipt = json.loads(raw)
    require(profile_identity(receipt, control, control_sha, WINDOW, entries=ENTRIES) == (
            SEED, stock['host_sha256'], stock['library_sha256'])
            and digest(run / 'save/save_0/main') == SEED and not (run / 'data/mods').exists(),
            'Expected the exact unchanged private stock checkpoint, direct host and generated library')
    log = bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace')
    require('[input] scripted run: keyboard, mouse and controllers ignored' in log,
            'The native stock trace did not use only the internal Continue input')
    result = observe(log, read_profile(run, WINDOW, allow_entry_samples=True))
    return {'kind': 'za_stock_wild_pass_owner_live_returns', 'native_receipt_sha256': sha256(raw).hexdigest(),
            'static_incoming_report_sha256': STATIC_SHA, 'stock_present_window': list(WINDOW),
            'original_continue_only': True, **result, 'register_operands_exported': False}


def self_test():
    def sample(target, returned):
        return f'[x0] f1111 {BASE + target:010x} x0 0 lr {BASE + returned:010x}\n'

    expected = {BASE + OWNER: 1, BASE + PASS: 1}
    first = sample(OWNER, CANDIDATES[0][1] + 4) + sample(PASS, PASS_SITE + 4)
    positive = observe(first, expected)
    assert positive['unique_original_live_incoming_return']['native_return_count'] == 1
    assert positive['exact_owner_to_pass_return_count'] == 1
    unknown = observe(sample(OWNER, PASS_SITE + 4) + sample(PASS, PASS_SITE + 4), expected)
    assert unknown['unattributed_scheduler_return_count'] == 1 and unknown['unique_original_live_incoming_return'] is None
    assert not observe('', {})['stock_owner_entries']
    for bad in (first.replace('f1111', 'f1300'), first.replace('x0 0', 'x0 malformed'), first + first):
        try:
            observe(bad, expected)
        except ValueError:
            pass
        else:
            raise AssertionError('Incomplete or out-of-scope native return samples accepted')
    print('Exact incoming return, unclassified caller, zero counts and refusal fixtures passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(verify(), allow_nan=False), flush=True)
