"""Find where the original request borrows its scene reference."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_plus_consumer import cached_analyzer
from za_hotel_2f_destination_operands import OPERAND_SHA
from za_hotel_2f_producer_links import STOCK_MAIN_SHA
from za_hotel_selected_job_value_flow import projection_word
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import QA, bounded_bytes
from za_station_callback_setup import analyze, complete_store, contiguous, dispatch_paths


ENTRY, REQUEST, STOP = 0x23FACC, 0x23FE1C, 0x244324
NONEMPTY = 0x241B5C
FRAME_FROM_SP, OWNER_SLOT, REQUEST_SLOT = 288, 224, 48
NATIVE_SHA = '145d4b1489c42e7fc690b2532a5bb0610d6a1074e903e7f5f975116fd53ab932'
SOURCE_JOB = 'paldea-unified-za-station-scene-carrier-source-01'
SOURCE_SHA = 'bb7261d08e5248b7cd49d0735706ba8cc7c0ce31dcc9ab359205f1c5588121e0'
LIVE_OWNER_JOB = 'paldea-unified-za-adieu-academy-owner-01'
LIVE_OWNER_SHA = '47847eb90d0b7980e0dd575317f8f590efd798f65a8ec1e3d4023abeb96cad67'
HANDLE_CALL, HANDLE_LOOKUP, HANDLE_END = 0x23FDA8, 0x244D24, 0x244E44
HANDLE_SLOT = 184


def frame_alias(row):
    operands = list(row['operands'])
    if not operands:
        return row
    memory = operands[-1]
    if memory[:3] in (('mem', 'fp', ''), ('mem', 'fp', None)) and not row['writeback']:
        operands[-1] = ('mem', 'sp', '', FRAME_FROM_SP + memory[3])
    if (row['operation'] in ('add', 'sub') and len(operands) == 3
            and operands[1] == ('reg', 'fp') and operands[2][0] == 'imm'):
        at = FRAME_FROM_SP + (1 if row['operation'] == 'add' else -1) * operands[2][1]
        return row | {'operation': 'add', 'operands': [operands[0], ('reg', 'sp'), ('imm', at)]}
    return row | {'operands': operands}


def summarize(decoded, text_lo, text_hi):
    chosen, _ = dispatch_paths(decoded, ENTRY, REQUEST, STOP)
    by_site = {row['address']: row for row in chosen}
    require(by_site[0x23FAEC]['operands'] == [('reg', 'fp'), ('reg', 'sp'), ('imm', FRAME_FROM_SP)]
            and by_site[0x23FDC8]['operands'] == [('reg', 'x8'), ('mem', 'fp', None, -64)]
            and by_site[0x23FDCC]['operands'] == [('reg', 'x8'), ('mem', 'x8', None, 72)]
            and by_site[0x23FDD0]['operands'][-1] == ('imm', NONEMPTY), 'The exact scene-owner lookup or branch changed')
    additional_sp_writes = [row['address'] for row in chosen if row['address'] != ENTRY and 'sp' in row['written']]
    require(not additional_sp_writes, 'The callback changes SP on a supported request path')
    slots = {}
    for name, offset in (('owner', OWNER_SLOT), ('request', REQUEST_SLOT)):
        sources = [frame_alias(row) for row in chosen]
        stores = [{'site': hex(row['address']), 'operation': row['operation'], 'operands': row['operands']}
                  for row in sources if complete_store(row, offset, 8) in ('complete', 'partial')]
        calls = [call for block in contiguous(sources)
                 for call in analyze(block, text_lo, text_hi, offset, 8)['out_slot_address_argument_callers']]
        slots[name] = {'sp_offset': offset, 'fixed_stores': stores, 'fixed_address_calls': calls}
    nonempty = []
    for site in range(NONEMPTY, NONEMPTY + 0x40, 4):
        row = by_site.get(site)
        if row is None:
            break
        nonempty.append({'site': hex(site), 'operation': row['operation'], 'operands': row['operands']})
        if row['operation'] in ('b', 'br', 'ret'):
            break
    return {'local_slots': slots, 'nonempty_scene_path_block': nonempty, 'supported_request_words': len(chosen),
            'live_constructor_or_caller_verified': False}


def producer_operands(stock, decoder, arm):
    prior = released_report(SOURCE_JOB, SOURCE_SHA)
    calls = prior['local_slots']['owner']['fixed_address_calls']
    candidates = [(int(row['site'], 16), int(row['direct_target_module_offset'], 16), row['input_registers']) for row in calls]
    require(candidates == [(0x23FDA8, 0x244D24, ['x8']), (0x23FFA0, 0x495660, ['x8']),
                           (0x2400B4, 0x38B90, ['x8']), (0x2400C4, 0x2452B4, ['x0']),
                           (0x241540, 0x244D24, ['x8'])], 'The exact five owner-slot callers changed')

    def window(start, end):
        words = [projection_word(ins, arm) for ins in decoder.disasm(stock.image[start:end], start)]
        require([row['address'] for row in words] == list(range(start, end, 4)), 'Expected a complete bounded native window')
        return [{'site': hex(row['address']), 'operation': row['operation'], 'operands': row['operands']} for row in words]

    extents = stock.eh_frame_ranges()
    bodies = []
    for target in sorted({target for _, target, _ in candidates}):
        matches = {end for entry, end in extents if stock.lo <= entry == target < end <= stock.hi}
        if len(matches) == 1:
            end, = matches
            bodies.append({'entry': hex(target), 'body_end': hex(end), 'first_words': window(target, min(end, target + 0x60))})
        else:
            bodies.append({'entry': hex(target), 'body_end': None, 'first_words': []})
    return {'prior_source_sha256': SOURCE_SHA,
            'caller_setup': [{'site': hex(site), 'callee': hex(target), 'address_registers': registers,
                              'words': window(site - 0x18, site + 4)} for site, target, registers in candidates],
            'candidate_bodies': bodies, 'live_constructor_or_caller_verified': False}


def handle_member_alias(row):
    operands = [
        (operand[0], 'frame_sp', *operand[2:]) if operand[:2] in (('reg', 'sp'), ('mem', 'sp')) else operand
        for operand in row['operands']
    ]
    if not operands:
        return row
    memory = operands[-1]
    if memory[:3] in (('mem', 'x19', ''), ('mem', 'x19', None)) and not row['writeback']:
        operands[-1] = ('mem', 'sp', '', memory[3])
    if row['operation'] == 'add' and len(operands) == 3 and operands[1] == ('reg', 'x19') and operands[2][0] == 'imm':
        operands[1] = ('reg', 'sp')
    return row | {'operands': operands}


def handle_source(stock, decoder, arm):
    live = released_report(LIVE_OWNER_JOB, LIVE_OWNER_SHA)
    expected = {'carrier_kind': 'scene', 'scene_key_verified': True, 'supplier_call': '23fda8',
                'supplier_output_slot_matches': True, 'supplier_input_nonempty': True,
                'owner_reference_equals_request': True}
    require(live['academy_arrival'] is True and live['observed_request'] == expected,
            'The exact live handle-supplier witness changed')

    def decode_range(start, end):
        words = [projection_word(ins, arm) for ins in decoder.disasm(stock.image[start:end], start)]
        require([row['address'] for row in words] == list(range(start, end, 4)), 'The exact source body did not decode')
        return words

    selected, _ = dispatch_paths(decode_range(ENTRY, STOP), ENTRY, HANDLE_CALL, STOP)
    require([row['address'] for row in selected if '19' in row['written']] == [0x23FAF0],
            'The native callback receiver changed on a supported path')
    aliases = [handle_member_alias(row) for row in selected]
    exact = [{'site': hex(row['address']), 'operation': row['operation'], 'operands': row['operands']}
             for row in aliases if complete_store(row, HANDLE_SLOT, 8) in ('complete', 'partial')]
    calls = [call for block in contiguous(aliases)
             for call in analyze(block, stock.lo, stock.hi, HANDLE_SLOT, 8)['out_slot_address_argument_callers']]
    require((HANDLE_LOOKUP, HANDLE_END) in stock.eh_frame_ranges(), 'The exact handle supplier body changed')
    tail = [{'site': hex(row['address']), 'operation': row['operation'], 'operands': row['operands'],
             'operand_transforms': row['transforms']}
            for row in decode_range(HANDLE_LOOKUP, HANDLE_END)]
    return {'live_supplier_report_sha256': LIVE_OWNER_SHA, 'callback_handle_offset': HANDLE_SLOT,
            'direct_prior_writes': exact, 'exact_member_address_callers': calls,
            'handle_lookup_body': tail, 'live_new_handle_producer_verified': False}


def run(*, producers=False, live_handle=False):
    raw = bounded_bytes(QA / 'adieu-academy-request-01/receipt.json', 128 << 10)
    require(sha256(raw).hexdigest() == NATIVE_SHA, 'The exact successful Academy request changed')
    source = released_report('paldea-unified-za-hotel-2f-destination-operands-01', OPERAND_SHA)
    require(any(row['site'] == '23fe1c' and row['operands'] == [{'relative_target': '2461ec'}]
                for window in source['windows'] for row in window['records']), 'The sealed request call changed')
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The original staged program changed')
    module, decoder, arm, _ = cached_analyzer()
    stock = module('main', path, 0, 'c')
    require((ENTRY, STOP) in stock.eh_frame_ranges(), 'The exact original callback extent changed')
    if live_handle:
        report = handle_source(stock, decoder, arm)
    elif producers:
        report = producer_operands(stock, decoder, arm)
    else:
        rows = [projection_word(ins, arm) for ins in decoder.disasm(stock.image[ENTRY:STOP], ENTRY)]
        report = summarize(rows, stock.lo, stock.hi)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The source changed during the read')
    print(json.dumps({'native_receipt_sha256': NATIVE_SHA, **report}), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--producers', action='store_true')
    mode.add_argument('--live-handle', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        store = {'operation': 'stur', 'operands': [('reg', 'x8'), ('mem', 'fp', None, -64)], 'writeback': False}
        assert complete_store(frame_alias(store), OWNER_SLOT, 8) == 'complete'
        assert complete_store(frame_alias(store), REQUEST_SLOT, 8) == 'disjoint'
        direct = store | {'operands': [('reg', 'x8'), ('mem', 'x19', None, 184)]}
        assert complete_store(handle_member_alias(direct), HANDLE_SLOT, 8) == 'complete'
        physical_stack = store | {'operands': [('reg', 'x8'), ('mem', 'sp', None, 184)]}
        assert complete_store(handle_member_alias(physical_stack), HANDLE_SLOT, 8) is None
    else:
        run(producers=args.producers, live_handle=args.live_handle)
