"""Check exact fixed-offset stores for the shared station/map callback admission field."""

from hashlib import sha256
import json

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_plus_consumer import cached_analyzer
from za_academy_gare_dispatch import summarize
from za_academy_independent_scene import NUMBERED
from za_hotel_2f_destination_operands import OPERAND_SHA
from za_hotel_2f_producer_links import STOCK_MAIN_SHA
from za_hotel_selected_job_value_flow import lane, projection_word
from za_native_archive_audit import BASE, staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_earliest_request import FRAME_WINDOW as STATION_WINDOW, RUN as STATION, admission as station_admission
from za_native_station_profile_diff import QA, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_native_trace_packs import PRIVATE


ENTRY, END = 0x23FACC, 0x244324
GATE_READ, BYTE, BASE_REGISTER = 0x23FE0C, 0xEC, 19
CALLBACK_LR, REQUEST, TAIL = 0x60ECEC, 0x2461EC, 0x244ECC
GARE = 'academy-gare-profile-accept-01'
GARE_SHA = '9e5b9cf1a4889d75be94b5a6998fc0ba4fabed8bba9012e76e16b090d0024297'
LIMIT, LOCAL_WORDS = 4, 10


def retained_admission():
    station_admission()
    control, control_sha = load_control(WORK / f'unified-za-{GARE}.json')
    job = f'paldea-unified-za-{GARE}'
    released = json.loads(bounded_bytes(PRIVATE / 'runs' / job / 'profile.json', 16 << 10))
    raw = bounded_bytes(QA / GARE / 'receipt.json', 32 << 10)
    require(sha256(raw).hexdigest() == GARE_SHA and (released['label'], released['status'], released['exit_code']) == (job, 'passed', 0)
            and released['lease_released'] is True and released['all_children_exited'] is True
            and control['input'].endswith(',3010:A:10'), 'The exact activated Academy map traversal changed')
    native = json.loads(raw)
    window = tuple(control['function_profile']['frames'])
    entries = control['function_profile']['entries']
    profile_identity(native, control | {'qa_save_seed': None}, control_sha, window, entries=entries)
    scene = native['academy_area_registry']['independent_scene']
    require(native['supplied_seed_verified'] is True and native['exit_code'] == 0
            and native['global_input_or_desktop_switch'] is False
            and scene['complete_scene_paths'] == [NUMBERED] and scene['complete_renderer_files'] == 388
            and scene['complete_colliders'] == 17, 'The accepted map action did not independently load Academy')
    map_profile = read_profile(QA / GARE, window, allow_entry_samples=True)
    station_profile = read_profile(QA / STATION, STATION_WINDOW, allow_entry_samples=True)
    fields = ('callback_count', 'request_count', 'tail_count')
    rows = [{field: counts.get(BASE + entry, 0) for field, entry in zip(fields, (ENTRY, REQUEST, TAIL), strict=True)}
            for counts in (station_profile, map_profile)]
    require([tuple(row.values()) for row in rows] == [(50, 0, 1), (55, 1, 1)],
            'The original station and positive Academy callback/request/tail counts changed')
    map_calls = summarize(QA / GARE, window, entries, map_profile)
    matches = [row for row in map_calls if row['entry'] == f'{BASE + ENTRY:x}']
    require(len(matches) == 1 and matches[0]['caller_return'] == f'{BASE + CALLBACK_LR:x}' and matches[0]['count'] == 55,
            'The positive map callback came from a different call site')
    prior = released_report('paldea-unified-za-hotel-2f-destination-operands-01', OPERAND_SHA)
    sealed = {row['site']: (row['operation'], row['operands']) for window in prior['windows'] for row in window['records']}
    require(sealed['23faf0'] == ('mov', [{'reg': 'x19'}, {'reg': 'x0'}])
            and sealed[f'{GATE_READ:x}'] == ('ldrb', [{'reg': 'w8'},
                {'base': 'x19', 'index': None, 'offset': BYTE, 'writeback': False}])
            and sealed['23fe10'] == ('cbz', [{'reg': 'w8'}, {'relative_target': '23fe20'}])
            and sealed['23fe1c'] == ('bl', [{'relative_target': f'{REQUEST:x}'}])
            and sealed['23fe24'] == ('bl', [{'relative_target': f'{TAIL:x}'}]),
            'The exact native base copy, test or two outcomes changed')
    return dict(zip(('adieu', 'academy_map_accept'), rows, strict=True))


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def fixed_store(word):
    """Admit only integer STR, STUR or offset STP/STNP on the exact x19 base."""
    if (word >> 5) & 31 != BASE_REGISTER:
        return None
    if word & 0x3FC00000 == 0x39000000:
        width = 1 << (word >> 30)
        return ((word >> 10) & 4095) * width, width
    if word & 0x3FE00C00 == 0x38000000:
        return signed((word >> 12) & 511, 9), 1 << (word >> 30)
    if word & 0x7FC00000 in (0x29000000, 0x28000000):
        width = 8 if word >> 31 else 4
        return signed((word >> 15) & 127, 7) * width, 2 * width
    return None


def overlaps_gate(image, begin, end):
    require(0 <= begin < end <= len(image) and end - begin <= END - ENTRY and (end - begin) % 4 == 0,
            'Expected the exact bounded callback extent')
    sites = []
    for at in range(begin, end, 4):
        fields = fixed_store(int.from_bytes(image[at:at + 4], 'little'))
        if fields and fields[0] <= BYTE < fields[0] + fields[1]:
            sites.append((at, *fields))
    return sites


def origin(rows, name):
    if name in ('xzr', 'wzr'):
        return 'zero_register'
    for row in reversed(rows):
        op, operands = row['operation'], row['operands']
        if op in ('b', 'bl', 'br', 'blr', 'ret') or op.startswith(('b.', 'bc.', 'cb', 'tb')):
            return 'unresolved_across_control'
        if lane(name) not in row['written']:
            continue
        if len(operands) > 1 and operands[0] == ('reg', name) and op == 'mov' and operands[1][0] == 'imm':
            return 'local_zero_immediate' if operands[1][1] == 0 else 'local_nonzero_immediate'
        if op.startswith('ld') and any(operand[0] == 'mem' for operand in operands):
            return 'local_memory_load'
        if op == 'mov' and len(operands) == 2 and operands[1] == ('reg', 'x0') and name == 'x19' and row['address'] == ENTRY + 0x24:
            return 'direct_entry_x0_copy'
        return 'other_local_definition'
    return 'unresolved_in_local_window'


def inspect(native, decoder, arm):
    extents = native.eh_frame_ranges()
    owners = {end for start, end in extents if native.lo <= start == ENTRY < end <= native.hi}
    require(owners == {END}, 'The exact callback FDE changed')
    matches = overlaps_gate(native.image, ENTRY, END)
    result = {'callback_extent_bytes': END - ENTRY, 'exact_fixed_store_matches': len(matches), 'candidate_windows': []}
    if len(matches) > LIMIT:
        return result | {'status': 'exact_store_count_exceeds_window_bound'}
    for at, offset, width in matches:
        start = max(ENTRY, at - LOCAL_WORDS * 4)
        rows = [projection_word(ins, arm) for ins in decoder.disasm(native.image[start:at + 4], start)]
        require(len(rows) * 4 == at + 4 - start, 'A selected store window did not fully decode')
        last = rows[-1]
        op, operands = last['operation'], last['operands']
        require(op.startswith(('str', 'stur', 'stp', 'stnp')) and not last['writeback']
                and operands[-1] == ('mem', 'x19', None, offset) and all(operand[0] == 'reg' for operand in operands[:-1]),
                'The exact store decoder disagrees with its fixed-offset operand')
        index = min((BYTE - offset) // (width // (len(operands) - 1)), len(operands) - 2)
        result['candidate_windows'].append({'store_module_offset': f'{at:x}', 'before_gate_in_code_order': at < GATE_READ,
                                            'window_words': len(rows), 'base_local_source': origin(rows[:-1], 'x19'),
                                            'gate_covering_value_local_source': origin(rows[:-1], operands[index][1])})
    return result | {'status': 'fixed_store_candidates' if matches else 'no_fixed_integer_store_to_same_base_and_byte'}


def main():
    evidence = retained_admission()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact staged Z-A program changed')
    module, decoder, arm, _ = cached_analyzer()
    metadata = inspect(module('main', path, 0, 'c'), decoder, arm)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The stock source changed')
    print(json.dumps({'stock_main_sha256': STOCK_MAIN_SHA, 'paired_native_path_counts': evidence, **metadata,
                      'store_execution_or_same_object_proved': False, 'typed_jump_request_producer_verified': False,
                      'instruction_bytes_or_operands_exported': False}), flush=True)


if __name__ == '__main__':
    main()
