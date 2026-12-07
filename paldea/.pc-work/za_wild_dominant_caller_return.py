"""Classify the bounded saved return addresses of the dominant stock scheduler caller."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json

from build_za_hotel_host_clock import STOCK, STOCK_RECEIPT_SHA, digest, require
from verify_violet_academy_walk_runtime import completed_run
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, X0, cached_analyzer
from za_hotel_selected_job_value_flow import direct_load, projection_word
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, MAX_PROFILE_BYTES, MAX_ROWS, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_wild_dominant_caller_incoming import RECEIVER_SHA, admission as retained_profiles
from za_wild_dominant_caller_receiver import OWNER
from za_wild_load_stack import SEED
from za_wild_pass_owner_incoming import OUTDOOR_OWNER_SHA
from za_wild_pass_owner_return import CAPTURES, MAX_SAMPLES, WINDOW, authored_control as previous_control


RUN = 'stock-wild-dominant-return-01'
JOB = f'paldea-unified-za-{RUN}'
ENTRY = f'{BASE + OWNER:010x}'
ENTRIES = [ENTRY]
INCOMING_JOB = 'paldea-unified-za-wild-dominant-caller-incoming-01'
INCOMING_SHA = '6e0f2508de29997322945da470972b11f3ea03da31c30b822ac02c3929d4aceb'
NATIVE_SHA = 'f64efa59a86f7d789ac5fb37d310b72a5bb4dd1bbe56ea45f3164bb498173662'
HISTOGRAM_SHA = '7dd9671ee288abe9e270a31ecf095820510fe68b72a71c31789c271140459bcd'
LOG_SHA = '288aaa2d3d73113827b54a11e2b9ee06b46af6ce4135cdb0c5043420c56f2073'
RETAINED_RETURNS = Counter({BASE + 0x29C855C: 17, BASE + 0x6ACDC8: 10, BASE + 0x29C8094: 36})
MAX_RETURNS = 8


def authored_control():
    old, _ = previous_control()
    control, pin = load_control(WORK / f'unified-za-{RUN}.json')
    require(control == old | {'label': RUN, 'function_profile': {'frames': list(WINDOW), 'entries': ENTRIES}},
            'Expected the same private Continue and exactly one original function sampled')
    return control, pin


def admission():
    authored_control()
    report = released_report(INCOMING_JOB, INCOMING_SHA)
    require(report['dominant_receiver_report_sha256'] == RECEIVER_SHA and report['poco_receipt_sha256'] == OUTDOOR_OWNER_SHA
            and report['static_exact_direct_branches'] == 2 and report['unowned_or_self_branch_matches'] == 0
            and report['source_candidates_seen_in_positive_stock_windows'] == 0 and report['upstream_entry_candidate'] is None,
            'Expected the released two inactive stock immediate branch candidates')
    return retained_profiles()


def observe(log, histogram, *, target=OWNER):
    entry = f'{BASE + target:010x}'
    samples = Counter()
    total = 0
    require(len(histogram) < MAX_ROWS, 'The stock profile reached its address capacity')
    for line in log.splitlines():
        if not line.startswith('[x0]'):
            continue
        mark = X0.fullmatch(line)
        require(mark is not None and mark[2] == entry and WINDOW[0] <= int(mark[1]) <= WINDOW[1],
                'Unexpected return sample outside the single exact stock entry or frame interval')
        lr = int(mark[4], 16)
        require(lr % 4 == 0 and total < MAX_SAMPLES, 'The exact native return sample extent is invalid')
        samples[lr] += 1
        total += 1
        require(len(samples) <= MAX_RETURNS, 'Too many different native return addresses for this exact projection')
    require(total == histogram.get(BASE + target, 0), 'The live return samples do not cover the complete entry count')
    return samples


def checked_native():
    control, pin = authored_control()
    root = QA / RUN
    completed_run(root, JOB, CAPTURES)
    build = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(build).hexdigest() == STOCK_RECEIPT_SHA, 'The exact original Z-A 2.0.2 build changed')
    stock = json.loads(build)
    raw = bounded_bytes(root / 'receipt.json', 64 << 10)
    require(sha256(raw).hexdigest() == NATIVE_SHA, 'The exact completed native return replay changed')
    native = json.loads(raw)
    require(profile_identity(native, control, pin, WINDOW, entries=ENTRIES) == (
        SEED, stock['host_sha256'], stock['library_sha256']) and digest(root / 'save/save_0/main') == SEED
        and not (root / 'data/mods').exists(), 'The original stock host, checkpoint or input contract changed')
    raw_log = bounded_bytes(root / 'game.log', MAX_LOG_BYTES)
    raw_proof = bounded_bytes(root / 'fnprof.txt', MAX_PROFILE_BYTES)
    require((sha256(raw_log).hexdigest(), sha256(raw_proof).hexdigest()) == (LOG_SHA, HISTOGRAM_SHA),
            'The retained complete native log or histogram changed')
    log = raw_log.decode('utf-8', errors='replace')
    require('[input] scripted run: keyboard, mouse and controllers ignored' in log, 'The scoped native replay lost private input mode')
    histogram = read_profile(root, WINDOW, allow_entry_samples=True)
    returns = observe(log, histogram)
    require(returns == RETAINED_RETURNS, 'The retained 63 scheduler entries have different return counts')
    return NATIVE_SHA, returns, histogram


def link_shape(row, preceding, *, target=OWNER):
    operation, operands = row['operation'], row['operands']
    if operation == 'bl' and len(operands) == 1 and operands[0][0] == 'imm':
        return 'direct_call_to_sampled_entry' if operands[0][1] == target else 'direct_call_to_different_entry', False
    if operation == 'blr' and len(operands) == 1 and operands[0][0] == 'reg' and operands[0][1].startswith('x'):
        load = None if preceding is None else direct_load(preceding)
        fixed = bool(load and load[0] == operands[0][1][1:] and load[1][1] not in ('sp', 'fp', 'x29')
                     and not load[1][2] and load[2] == 8)
        return 'indirect_link_site', fixed
    return 'unresolved_link_site', False


def inspect(native, decoder, arm, samples, histograms, poco, *, target=OWNER):
    extents = native.eh_frame_ranges()
    seeds = set(native.seeds())
    require(0 < len(extents) <= 350_000 and target in seeds and len(seeds) <= 600_000,
            'The exact original cached text worklist changed')
    rows, unresolved = [], 0

    def word(at):
        matching = list(decoder.disasm(native.image[at:at + 4], at))
        return projection_word(matching[0], arm) if len(matching) == 1 and matching[0].size == 4 else None

    for lr, count in sorted(samples.items()):
        ret = lr - BASE
        pc = ret - 4
        parents = {(lo, hi) for lo, hi in extents if lo <= pc < ret < hi} if native.lo <= pc < ret < native.hi else set()
        if len(parents) != 1 or (owner := next(iter(parents))[0]) not in seeds:
            unresolved += count
            continue
        row = word(pc)
        shape, fixed = (link_shape(row, word(pc - 4) if owner <= pc - 4 else None, target=target)
                        if row else ('unresolved_link_site', False))
        rows.append({'return_module_offset': f'{ret:x}', 'source_owner_module_offset': f'{owner:x}',
                     'stock_native_samples': count, 'call_form_at_return_minus_four': shape,
                     'adjacent_fixed_width_slot_load_to_branch_register': fixed,
                     'enclosing_entry_counts_in_retained_stock_windows_and_this_run': [h.get(BASE + owner, 0) for h in histograms],
                     'enclosing_entry_count_in_complete_matched_poco': poco.get(BASE + owner, 0)})
    return {'exact_scheduler_caller_entries': sum(samples.values()), 'returns_with_source_extent_and_worklist': rows,
            'unresolved_return_sample_count': unresolved,
            'all_retained_returns_normalized': bool(rows) and unresolved == 0,
            'single_profiled_return': len(rows) == 1 and unresolved == 0}


def probe():
    histories, poco = admission()
    receipt, samples, recent = checked_native()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'Expected the exact original Z-A 2.0.2 native module')
    module, decoder, arm, _ = cached_analyzer()
    findings = inspect(module('main', path, 0, 'c'), decoder, arm, samples, [*histories, recent], poco)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The original native module changed')
    return {'kind': 'za_stock_dominant_wild_caller_live_return', 'native_receipt_sha256': receipt,
            'native_histogram_sha256': HISTOGRAM_SHA,
            'direct_probe_sha256': INCOMING_SHA, 'poco_profile_receipt_sha256': OUTDOOR_OWNER_SHA,
            'native_profile_present_bounds': list(WINDOW), **findings,
            'indirect_runtime_target_at_exact_site_verified': False, 'registration_or_guest_arguments_verified': False,
            'unowned_addresses_or_native_words_emitted': False}


def self_test():
    control, _ = authored_control()
    assert control['input'] == '900:A:10'
    lr = 0x7000002024
    line = f'[x0] f1101 {ENTRY} x0 414 lr {lr:x}'
    assert observe(line, {BASE + OWNER: 1}) == {lr: 1}
    for invalid in (line + '\n' + line, line.replace('f1101', 'f1400'), line.replace(ENTRY, '7000424e7c')):
        try:
            observe(invalid, {BASE + OWNER: 1})
        except ValueError:
            pass
        else:
            raise AssertionError('Malformed, repeated or out-of-window sample accepted')
    assert link_shape({'operation': 'bl', 'operands': [('imm', OWNER)]}, None) == ('direct_call_to_sampled_entry', False)
    assert link_shape({'operation': 'bl', 'operands': [('imm', 1)]}, None) == ('direct_call_to_different_entry', False)
    load = {'operation': 'ldr', 'operands': [('reg', 'x9'), ('mem', 'x19', None, 8)], 'writeback': False}
    assert link_shape({'operation': 'blr', 'operands': [('reg', 'x9')]}, load) == ('indirect_link_site', True)
    print('Exact single-entry counting, out-of-window refusal, direct and indirect link shapes passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
