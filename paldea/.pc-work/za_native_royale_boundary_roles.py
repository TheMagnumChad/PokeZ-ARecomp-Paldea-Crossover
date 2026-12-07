"""Identify only the two independently observed stock Royale boundary routines."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from za_native_mega_request_caller_slice import (
    BUILD, PARSER_PINS, PRIVATE, STOCK_MAIN, TOOLS, add_cached_tools, extent, pinned, require, staged_main_path,
)


BOUNDARY_SHA = '690d6f09ddbda5c0a768685a9f491dab663da5c04222418eaf7cf6a27668531a'
HIST_SHA = '301ff6f694c956fd99e17b5633a05596659fb9022e06560d095451a090fe8515'
NATIVE = {'hold': '9ebeb204db4a766a6038fc035464d6edb0d4476701bf7f6c5bacafec8f6cbd4b',
          'approach': '7a29043482ed84025316c7acc35bd6382f3dbe77cec2e8a1e64067c06d56bc49'}
VISUALS = {'hold_gate': '1dd0e798018f754b027db4a154ffc43eec9674ee324a8ea7cea6c4c0d3ebf348',
           'hold_without_challenge': 'ebb6bab5540de37173feaebbbc307a61572c906947e22a332266871640bb4d9a',
           'approach_gate': '4333fbf30810be67cc6198de52501e1f4298ae73e353c42a1c8bf31a89f9e040',
           'approach_challenge': 'b3cbceba9604189825d1d20f5f1a05306c0a62d3c0e28d48a0a056450c7a1e55'}
BEFORE, AFTER = 0x138c80, 0x18a3f28
WINDOW_SAMPLES = [5220, 5240]
TIME_LIMIT = .82


def admission():
    runs = {}
    for role, pin in NATIVE.items():
        name = 'stock-royale-bound-' + role + '-01'
        job = 'paldea-unified-za-' + name
        status = PRIVATE / 'runs' / job / 'profile.json'
        require(0 < status.stat().st_size <= 16 << 10, 'The completed exact boundary lease is outside its metadata bound')
        lease = json.loads(status.read_bytes())
        receipt = json.loads(pinned(PRIVATE / 'unified-za-qa' / name / 'receipt.json', 32 << 10, pin))
        require((lease['label'], lease['status'], lease['exit_code']) == (job, 'passed', 0)
                and lease['all_children_exited'] is True and lease['lease_released'] is True
                and receipt['global_input_or_desktop_switch'] is False,
                'Expected the exact completed isolated boundary run')
        runs[role] = {'native_receipt_sha256': pin, **receipt['royale_event_state']}
    hold, approach = (runs[role]['entry_boundary'] for role in NATIVE)
    bracket = approach['field_to_event_battle_adjacent_entries']
    require(bracket == [{'present': 5233, 'module': 'sdk', 'entry_offset': hex(BEFORE)},
                        {'present': 5234, 'module': 'main', 'entry_offset': hex(AFTER)}]
            and hold['event_battle_entries'] == 0 and approach['broken_entry_adjacency_count'] == 0,
            'The two exact CPU-entry witnesses changed')
    prior = {'kind': 'za_stock_royale_state_boundary', 'prior_narrow_histogram_sha256': HIST_SHA,
             'reviewed_visuals': VISUALS, 'present_sample_bounds': WINDOW_SAMPLES,
             'same_cpu_thread_entry_bracket': bracket, 'runs': runs, 'store_site_or_writer_thread_verified': False,
             'trainer_owner_or_roster_verified': False}
    require(sha256(json.dumps(prior).encode()).hexdigest() == BOUNDARY_SHA,
            'The exact previously verified same-thread visual readback changed')
    return bracket


def sdk_role():
    from za_hotel_2f_sdk_request_symbols import INPUT, SDK_BUILD_ID, SDK_SHA, inspect_sdk

    role = inspect_sdk(INPUT / 'za/exefs/sdk', sites={'field_main_entry': BEFORE})['field_main_entry']
    if role['exact_match_count'] == 1:
        start = int(role['entry_module_offset'], 16)
        role['end_module_offset_exclusive'] = hex(start + role['function_bytes'])
    return {'module_build_id': SDK_BUILD_ID, 'module_sha256': SDK_SHA, 'routine': role}


def main_role(deadline):
    from za_native_mega_request_caller_slice_recovery import native_from_exact_bytes

    for name, digest in PARSER_PINS.items():
        pinned(TOOLS / name, 128 << 10, digest)
    add_cached_tools()
    import analyze
    import nso
    require(Path(nso.__file__).resolve() == TOOLS / 'nso.py' and Path(analyze.__file__).resolve() == TOOLS / 'analyze.py'
            and monotonic() < deadline, 'The cached pinned analysis tools or exact deadline changed before input')
    path = staged_main_path()
    before = path.stat()
    native = native_from_exact_bytes(nso, path, pinned(path, 40 << 20, STOCK_MAIN))
    low, text_size = native.text
    require(native.build_id == BUILD.rstrip('0') and low <= AFTER < low + text_size,
            'The exact first EventBattle main entry was outside admitted stock text')
    try:
        lo, hi = extent(native.image, native.eh_start, native.eh_end, AFTER, analyze.read_encoded)
    except ValueError:
        role = {'status': 'no_checked_nonoverlapping_fde', 'exact_stock_text_site': True}
    else:
        require(low <= lo <= AFTER < hi <= low + text_size, 'The exact indexed unwind owner left stock text')
        role = {'status': 'exact_indexed_fde_start' if lo == AFTER else 'inside_exact_indexed_fde',
                'fde_entry_module_offset': hex(lo), 'fde_end_module_offset_exclusive': hex(hi),
                'function_bytes': hi - lo, 'site_offset_from_entry': AFTER - lo}
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
            'The exact staged stock main changed during the metadata check')
    return {'module_build_id': BUILD, 'module_sha256': STOCK_MAIN, 'routine': role}


def probe(module):
    deadline = STARTED + TIME_LIMIT
    first, following = admission()
    result, endpoint = (sdk_role(), first) if module == 'sdk' else (main_role(deadline), following)
    require(monotonic() < deadline, 'The exact one-second routine role check exceeded its deadline')
    return {'kind': 'za_stock_royale_boundary_routine_role', 'boundary_readback_sha256': BOUNDARY_SHA,
            'observed_endpoint': endpoint, **result, 'original_instructions_emitted': False,
            'state_store_or_writer_thread_verified': False}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', choices=('main', 'sdk'))
    mode.add_argument('--check-inputs', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe(args.probe)), flush=True)
    else:
        print(json.dumps({'boundary_readback_sha256': BOUNDARY_SHA, 'observed_endpoints': admission()}), flush=True)
