"""Read the bounded native wild picker and actor creation entry observations."""

from collections import Counter
from hashlib import sha256
import json
import re

from build_za_hotel_host_clock import STOCK, STOCK_RECEIPT_SHA, digest, require
from verify_violet_academy_plus_consumer import cached_analyzer
from verify_violet_academy_walk_runtime import completed_run
from za_hotel_2f_producer_links import STOCK_MAIN_SHA
from za_native_archive_audit import staged_main_path
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_wild_load_stack import SEED


BASE = 0x7000000000
ENTRIES = {'pass': 0x92228, 'pick': 0x2DE390, 'create': 0x5E5A38, 'generate': 0x656060}
GEN_RETURN = 0x5E6DC4  # The translated 2.0.2 return address inside WildCreate.
X0 = re.compile(r'\[x0\] f([0-9]{1,5}) ([0-9a-f]{10}) x0 ([0-9a-f]{1,16}) lr ([0-9a-f]{10})')


def verify_native_calls():
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact staged Z-A 2.0.2 program changed')
    module, decoder, arm, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    ranges = native.eh_frame_ranges()

    def word(at):
        require(native.lo <= at < at + 4 <= native.hi, 'The checked call left native text')
        instruction, = decoder.disasm(native.image[at:at + 4], at)
        return instruction

    def direct(site, destination):
        call = word(site)
        require(call.mnemonic == 'bl' and call.operands[0].imm == destination, 'The exact direct branch changed')

    def virtual(site, index, caller):
        call, load = word(site), word(site - 4)
        require(any(lo == caller and lo <= site < hi for lo, hi in ranges)
                and call.mnemonic == 'blr' and load.mnemonic == 'ldr'
                and load.operands[0].reg == call.operands[0].reg
                and load.operands[1].type == arm.ARM64_OP_MEM and load.operands[1].mem.disp == index,
                'The original virtual call no longer uses the exact spawner slot')

    direct(0x425288, ENTRIES['pass'])
    direct(0x92290, 0x931A8)
    virtual(0x93230, 0x78, 0x931A8)
    direct(0xDC9078, ENTRIES['pick'])
    virtual(0x92790, 0x80, ENTRIES['pass'])
    direct(GEN_RETURN - 4, ENTRIES['generate'])
    require(any(lo == ENTRIES['create'] and lo <= GEN_RETURN - 4 < hi for lo, hi in ranges),
            'The generation return no longer belongs to the mapped create routine')
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The staged program changed')
    return {'game_main_sha256': STOCK_MAIN_SHA, 'picker_dispatch_slot': '0x78',
            'creation_dispatch_slot': '0x80', 'creation_dispatch_call_site': '0x92790',
            'mapped_creation_calls_native_generation': True, 'active_creation_virtual_target_verified': False}


def observe(log, window, profile):
    events = {role: [] for role in ENTRIES}
    roles = {BASE + address: role for role, address in ENTRIES.items()}
    for line in log.splitlines():
        if not line.startswith('[x0]'):
            continue
        match = X0.fullmatch(line)
        require(match is not None, 'Malformed wild spawn entry marker')
        frame, site, arg, lr = int(match[1]), *(int(value, 16) for value in match.groups()[1:])
        require(window[0] <= frame <= window[1] and site in roles and lr % 4 == 0,
                'Unexpected profile window or function entry')
        events[roles[site]].append((frame, arg, lr - BASE))
    for role, site in ENTRIES.items():
        require(len(events[role]) == profile.get(BASE + site, 0), 'Profiles disagree with exact entry samples')
    pass_receivers = {(frame, receiver) for frame, receiver, _ in events['pass'] if receiver}
    return {
        'entries': {role: {'count': len(rows), 'first_present': rows[0][0] if rows else None,
                           'last_present': rows[-1][0] if rows else None,
                           'main_relative_returns': {hex(lr): count for lr, count in sorted(
                               Counter(lr for _, _, lr in rows).items())}}
                    for role, rows in events.items()},
        'create_same_present_and_receiver_as_pass': sum(
            (frame, receiver) in pass_receivers for frame, receiver, _ in events['create']),
        'generation_returns_inside_native_wild_create': sum(lr == GEN_RETURN for _, _, lr in events['generate']),
        'raw_register_arguments_reported': False,
    }


def main():
    runs = []
    stock_bytes = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(stock_bytes).hexdigest() == STOCK_RECEIPT_SHA, 'The exact owned stock host build changed')
    stock = json.loads(stock_bytes)
    expected = [f'{BASE + site:010x}' for site in ENTRIES.values()]
    common = []
    for ordinal in (1, 2):
        label = f'wild-spawn-handoff-{ordinal:02}'
        control, pin = load_control(WORK / f'unified-za-{label}.json')
        window = tuple(control['function_profile']['frames'])
        require(control['function_profile']['entries'] == expected, 'Expected the four exact 2.0.2 entry points')
        run = QA / label
        completed_run(run, f'paldea-unified-za-{label}', control['capture_frames'])
        raw = bounded_bytes(run / 'receipt.json', 16 << 10)
        receipt = json.loads(raw)
        require(profile_identity(receipt, control, pin, window, entries=expected) == (
            SEED, stock['host_sha256'], stock['library_sha256']) and digest(run / 'save/save_0/main') == SEED,
            'Expected the same unchanged private profile and exact 2.0.2 host')
        counts = read_profile(run, window, allow_entry_samples=True)
        log = bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace')
        require('[input] scripted run: keyboard, mouse and controllers ignored' in log,
                'Expected internal scripted input')
        common.append({k: v for k, v in control.items() if k not in ('label', 'function_profile')})
        runs.append({'window': window, 'receipt_sha256': sha256(raw).hexdigest(), **observe(log, window, counts)})
    require(common[0] == common[1] and runs[0]['window'][1] == runs[1]['window'][0],
            'Expected successive observation windows in matched native profiles')
    print(json.dumps({'kind': 'native_za_wild_spawn_handoff', 'runs': runs,
                      'verified_original_call_edges': verify_native_calls(),
                      'violet_encounter_input_or_actor_placement_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
