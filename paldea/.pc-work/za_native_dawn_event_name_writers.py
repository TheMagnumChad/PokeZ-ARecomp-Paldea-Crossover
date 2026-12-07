"""Find only explicit stock stores that are directly rooted in the verified event-name slot."""

from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from time import monotonic

import za_native_dawn_event_state as dawn
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, cached_analyzer
from za_hotel_selected_job_value_flow import projection_word
from za_native_archive_audit import staged_main_path
from za_native_station_profile_diff import MAX_LOG_BYTES, read_profile
from za_wild_pass_owner_registration import STOCK_PROFILES


NATIVE_SHA = 'b8290581844593e0de870b5490b62bb3b030d289c9ec6e1097f146a39ea59d5a'
LOG_SHA = '3a3939c63c88f123d60e8152815d9bc6d8fef050ef23a78a67b2972da8b12370'
BUILD_RECEIPT_SHA = '72a9ff5e8a9baa648006b88bb5ca5ea18f388c9448904dbd0ffc51fa3d49a3d3'
MANAGER, SLOT = 0x610b200, 0x610b3e0
PAGE = MANAGER & ~0xfff
MAX_TEXT_WORDS, MAX_ANCHORS, WINDOW, MAX_WRITERS = 16 << 20, 512, 14, 16
RETRY_ANCHORS, OBSERVED_ANCHORS = 640, 612


def admission():
    require = dawn.base.require
    run = dawn.QA / dawn.RUN
    native = dawn.native_receipt(dawn.RUN, NATIVE_SHA)[dawn.FLAG]
    raw = dawn.base.bounded_bytes(run / 'game.log', MAX_LOG_BYTES)
    trace = dawn.base.bounded_bytes(run / 'romfs-reads.log', 6 << 20)
    build = dawn.base.bounded_bytes(dawn.OUT / 'receipt.json', 16 << 10)
    require(sha256(raw).hexdigest() == LOG_SHA and sha256(build).hexdigest() == BUILD_RECEIPT_SHA
            and json.loads(build)['exact_main_build_id'] == dawn.BUILD
            and dawn.readback(raw.decode('utf-8', errors='replace'), trace.decode('ascii').splitlines()) == native,
            'The released exact dawn scene and category-only event-state witness changed')
    samples = native['state_sample_frames']
    require(native['exact_archive_trace_row'] == 1684 and native['prior_present_before_exact_read'] == 2180
            and native['following_present_after_exact_read'] == 2240
            and [(row['present'], row['state'], row['event_name_category'], row['event_name_matches_preceding_sample'])
                 for row in samples] == [(1940, 'field_main', 'empty', False), (2180, 'native_event', 'other_verified_name', False),
                                          (2240, 'native_event', 'other_verified_name', True), (2300, 'native_event', 'other_verified_name', True),
                                          (2480, 'native_event', 'other_verified_name', True)],
            'Expected the one stable verified named event before the exact scene read')
    for name, pin in dawn.AUTHORED.items():
        require(dawn.base.digest(dawn.LUMIOSE / name) == pin, 'The authored event-name role or 2.0.2 mapping changed')
    profiles = []
    for label, (window, _, _, pin) in STOCK_PROFILES.items():
        path = dawn.QA / label
        require(dawn.base.digest(path / 'fnprof.txt') == pin, 'An exact retained ordinary field profile changed')
        profiles.append(read_profile(path, window, allow_entry_samples=True))
    return profiles


def exact_anchors(words, low, *, cap=MAX_ANCHORS):
    import numpy as np

    dawn.base.require(words.ndim == 1 and words.dtype == np.dtype('<u4') and 0 < len(words) <= MAX_TEXT_WORDS,
                      'Expected bounded authenticated main text')
    index = np.flatnonzero((words & 0x9f000000) == 0x90000000)
    encoded = words[index]
    immediate = ((((encoded >> 5) & 0x7ffff) << 2) | ((encoded >> 29) & 3)).astype('int64')
    pc = low + 4 * index
    hits = pc[((pc & ~4095) + (((immediate ^ 0x100000) - 0x100000) << 12)) == PAGE]
    return len(hits), [int(site) for site in hits] if len(hits) <= cap else None


def rooted_writes(rows):
    seed, *body = rows
    op, args = seed['operation'], seed['operands']
    if op != 'adrp' or len(args) != 2 or args[0][0] != 'reg' or args[1] != ('imm', PAGE):
        raise ValueError('An exact event-manager page anchor did not decode as ADRP')
    roots = {args[0][1]: PAGE}
    results = []
    for row in body:
        op, args = row['operation'], row['operands']
        if op in ('b', 'bl', 'blr', 'br', 'ret', 'eret', 'svc', 'brk', 'cbz', 'cbnz', 'tbz', 'tbnz') or op.startswith(('b.', 'bc.', 'bra', 'bla')):
            break
        registers = [operand[1] for operand in args if operand[0] == 'reg']
        memory = [operand for operand in args if operand[0] == 'mem']
        value = None
        if not row['writeback'] and not any(any(part) for part in row['transforms']):
            if op in ('str', 'stur', 'stp') and len(memory) == 1 and len(registers) == (2 if op == 'stp' else 1):
                _, base, index, offset = memory[0]
                if not index and base in roots and all(reg.startswith('x') for reg in registers):
                    for lane, register in enumerate(registers):
                        if roots[base] + offset + 8 * lane == SLOT:
                            results.append((row['address'], 'explicit_zero_clear' if register == 'xzr' else 'register_value_unclassified'))
            elif op in ('add', 'sub') and len(args) == 3 and args[0][0] == args[1][0] == 'reg' and args[2][0] == 'imm':
                if args[1][1] in roots:
                    value = roots[args[1][1]] + args[2][1] * (1 if op == 'add' else -1)
            elif op == 'mov' and len(args) == 2 and args[0][0] == args[1][0] == 'reg':
                value = roots.get(args[1][1])
        for changed in row['written']:
            roots.pop(f'x{changed}' if changed.isdecimal() else changed, None)
        if value is not None and registers and registers[0].startswith('x') and registers[0] != 'xzr':
            roots[registers[0]] = value
        if not roots:
            break
    return results


def probe(*, retry=False):
    require = dawn.base.require
    profiles = admission()
    path = staged_main_path()
    before = path.stat()
    require(dawn.base.digest(path) == STOCK_MAIN_SHA, 'The exact original Z-A 2.0.2 program changed')
    module, decoder, arm, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    require(native.hi - native.lo == 4 * len(native.words), 'Expected authenticated and aligned stock text')
    deadline = monotonic() + 16
    cap = RETRY_ANCHORS if retry else MAX_ANCHORS
    anchor_count, anchors = exact_anchors(native.words, native.lo, cap=cap)
    if retry:
        require(anchor_count == OBSERVED_ANCHORS and anchors is not None,
                'The 612 exact page anchors from the first authenticated report did not reproduce')
    candidates = {}
    if anchors is not None:
        ranges = sorted({(lo, hi) for lo, hi in native.eh_frame_ranges() if native.lo <= lo < hi <= native.hi})
        seeds = set(native.seeds())
        require(0 < len(ranges) <= 350_000 and 0 < len(seeds) <= 600_000, 'The exact unwind or worklist extent changed')
        starts, prefix_max, last_end = [], [], 0
        for lo, hi in ranges:
            last_end = max(last_end, hi)
            starts.append(lo)
            prefix_max.append(last_end)
        for anchor in anchors:
            require(monotonic() < deadline, 'The bounded exact event-name store projection timed out')
            owners, index = [], bisect_right(starts, anchor) - 1
            while index >= 0 and prefix_max[index] > anchor and len(owners) < 2:
                lo, hi = ranges[index]
                if hi > anchor:
                    owners.append((lo, hi))
                index -= 1
            if len(owners) != 1:
                continue
            owner, end = next(iter(owners))
            if owner not in seeds:
                continue
            stop = min(end, anchor + 4 * WINDOW)
            decoded = [projection_word(ins, arm) for ins in decoder.disasm(native.image[anchor:stop], anchor)]
            if not decoded or len(decoded) * 4 != stop - anchor:
                continue
            for at, kind in rooted_writes(decoded):
                prior = candidates.setdefault(at, (owner, kind))
                require(prior == (owner, kind), 'One exact store matched inconsistent roots or ownership')
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and monotonic() < deadline,
            'The stock module changed or the exact store projection exceeded its deadline')
    rows = [{'owner_entry_offset': f'{owner:x}', 'store_site_offset': f'{at:x}', 'kind': kind,
             'retained_normal_field_owner_entries': [profile.get(BASE + owner, 0) for profile in profiles]}
            for at, (owner, kind) in sorted(candidates.items())] if len(candidates) <= MAX_WRITERS else []
    return {'kind': 'za_stock_dawn_exact_event_name_slot_writers', 'prior_named_native_dawn_receipt_sha256': NATIVE_SHA,
            'game_main_sha256': STOCK_MAIN_SHA, 'exact_page_anchor_count': anchor_count, 'max_words_per_anchor': WINDOW,
            'page_anchor_cap': cap, 'detailed_store_report_cap': MAX_WRITERS,
            'scope_status': ('exact_page_hit_cap' if anchors is None else 'writer_report_cap' if len(candidates) > MAX_WRITERS
                             else 'bounded_unique_owner_stores_reviewed'),
            'direct_store_site_count': len(candidates) if anchors is not None else None, 'direct_store_sites': rows,
            'live_dawn_store_caller_or_suppression_verified': False, 'raw_game_instructions_or_event_name_emitted': False}


def self_test():
    import numpy as np

    def row(pc, op, *args, written=()):
        return {'address': pc, 'operation': op, 'operands': args, 'writeback': False, 'transforms': [], 'written': written}

    # The addressed page is exact and the local test contains no original game instructions.
    immediate = PAGE >> 12
    encoded = 0x90000000 | ((immediate & 3) << 29) | ((immediate >> 2) << 5) | 9
    assert exact_anchors(np.array([encoded, 0], dtype='<u4'), 0) == (1, [0])
    repeated = np.full(OBSERVED_ANCHORS, encoded, dtype='<u4')
    assert exact_anchors(repeated, 0) == (OBSERVED_ANCHORS, None)
    assert exact_anchors(repeated, 0, cap=RETRY_ANCHORS) == (OBSERVED_ANCHORS, list(range(0, 4 * OBSERVED_ANCHORS, 4)))
    excess = np.full(RETRY_ANCHORS + 1, encoded, dtype='<u4')
    assert exact_anchors(excess, 0, cap=RETRY_ANCHORS) == (RETRY_ANCHORS + 1, None)
    seed = row(0, 'adrp', ('reg', 'x9'), ('imm', PAGE), written=('9',))
    manager = row(4, 'add', ('reg', 'x8'), ('reg', 'x9'), ('imm', MANAGER - PAGE), written=('8',))
    clear = row(8, 'str', ('reg', 'xzr'), ('mem', 'x8', None, SLOT - MANAGER))
    pair = row(12, 'stp', ('reg', 'x0'), ('reg', 'x1'), ('mem', 'x8', None, SLOT - MANAGER - 8))
    assert rooted_writes([seed, manager, clear, pair]) == [(8, 'explicit_zero_clear'), (12, 'register_value_unclassified')]
    assert not rooted_writes([seed, manager, row(6, 'bl'), clear])
    assert not rooted_writes([seed, manager, row(6, 'ldr', ('reg', 'x8'), written=('8',)), clear])
    print('Exact page anchor, 612-hit retry, fixed cap, clear, paired lane and overwritten-root fixtures passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--retry-exact-anchors', action='store_true')
    args = parser.parse_args()
    if args.probe or args.retry_exact_anchors:
        print(json.dumps(probe(retry=args.retry_exact_anchors)))
    else:
        self_test()
