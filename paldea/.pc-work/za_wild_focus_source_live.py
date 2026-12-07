"""Reconcile live selected-object calls with the verified native reference adapter."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json

from build_za_hotel_host_clock import STOCK, STOCK_RECEIPT_SHA, digest, require
from verify_violet_academy_walk_runtime import completed_run
from za_native_archive_audit import BASE
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import (
    HEX_SHA, MAX_FRAME_BYTES, MAX_LOG_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile,
)
from za_wild_focus_callers import WINDOW
from za_wild_focus_holder_source import SOURCE
from za_wild_focus_owner import TARGET
from za_wild_focus_profile import BEFORE, controls
from za_wild_load_stack import SEED
from za_wild_preview_provider import ROW


RUN = 'stock-wild-focus-source-01'
REFERENCES = ((0x445600, 0x444820), (SOURCE, 0x444830), (TARGET, 0x4448F0))
ENTRY = [BASE + at for at, _ in REFERENCES]


def native_calls(log, counts):
    totals, path = Counter(), defaultdict(list)
    for line in log.splitlines():
        if not line.startswith('[x0]'):
            continue
        marker = ROW.fullmatch(line)
        require(marker is not None, 'Malformed exact live reference marker')
        frame = int(marker[1])
        address, argument, link = (int(value, 16) for value in marker.groups()[1:])
        require(WINDOW[0] <= frame <= WINDOW[1] and address in ENTRY and sum(totals.values()) < 512,
                'The retained native caller count or time exceeds its scope')
        totals[address] += 1
        signature = (address - BASE, link - BASE)
        if signature in REFERENCES:
            require(argument > 0, 'Expected a live non-null incoming reference at the exact call')
            path[frame].append((signature, argument))
    require(set(totals) == set(ENTRY) and all(totals[address] == counts.get(address, 0) for address in ENTRY),
            'The exact caller markers do not cover the complete histogram')
    require(tuple(path) == tuple(range(3341, 3365)) and all(
        tuple(signature for signature, _ in sequence) == REFERENCES for sequence in path.values()),
        'The reference selection, adapter and preview calls do not recur once in order on each observed frame')
    counts = [len({sequence[i][1] for sequence in path.values()}) for i in range(len(REFERENCES))]
    return {'matched_live_reference_sequences': len(path), 'visual_lock_frame': 3360,
            'caller_and_destinations': [{'entry': hex(entry), 'return_site': hex(returns)} for entry, returns in REFERENCES],
            'distinct_argument_counts_in_call_order': counts, 'raw_argument_values_exported': False,
            'native_placement_or_field_actor_ownership_verified': False}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--before-sha256', required=True)
    parser.add_argument('--lock-sha256', required=True)
    review = parser.parse_args()
    require(all(HEX_SHA.fullmatch(value) for value in vars(review).values()), 'Expected the exact reviewed native lock frames')
    source = released_report('paldea-unified-za-stock-wild-focus-holder-source-01',
                             '1de5e623314a388caaf45423d85a011822d5333100feeb676ad7f1abc446fec6')
    for at, call in REFERENCES[:2]:
        require({'site': hex(call - 4), 'operation': 'bl', 'operands': [{'relative_target': f'{at:x}'}]}
                in source['caller_known_argument_operands'], 'A live candidate is absent from the exact native caller')
    control, pin = load_control(WORK / f'unified-za-{RUN}.json')
    _, (aim, _) = controls()
    entries = [f'{entry:010x}' for entry in ENTRY]
    require(control == aim | {'label': RUN, 'stop_frame': 3420, 'capture_frames': [BEFORE, 3360, 3400],
                              'function_profile': {'frames': list(WINDOW), 'entries': entries}}, 'The exact live reference control changed')
    run = QA / RUN
    completed_run(run, f'paldea-unified-za-{RUN}', control['capture_frames'])
    raw = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(raw).hexdigest() == STOCK_RECEIPT_SHA, 'The stock build receipt changed')
    build = json.loads(raw)
    receipt = json.loads(bounded_bytes(run / 'receipt.json', 16 << 10))
    require(profile_identity(receipt, control, pin, WINDOW, entries=entries) == (SEED, build['host_sha256'], build['library_sha256'])
            and digest(run / 'save/save_0/main') == SEED and not (run / 'data/mods').exists(), 'Expected the unchanged private seed and host')
    for frame, pin in ((BEFORE, review.before_sha256), (3360, review.lock_sha256)):
        path = run / 'data/build/frames' / f'frame_{frame:05d}.png'
        require(sha256(bounded_bytes(path, MAX_FRAME_BYTES)).hexdigest() == pin, 'The reviewed stock frame changed')
    calls = native_calls(bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace'),
                         read_profile(run, WINDOW, allow_entry_samples=True))
    print(json.dumps(calls), flush=True)


if __name__ == '__main__':
    main()
