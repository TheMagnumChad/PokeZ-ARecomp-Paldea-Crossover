"""Compare only the verified game-side wake stack in the two stock floor choices."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from build_za_hotel_host_clock import require
from story_avatar_uniform_trace import pinned
from verify_violet_academy_walk_runtime import completed_run
from za_hotel_2f_dispatch_clock import DIFFERENCE, TRACE
from za_native_scene_delivery import QA
from za_native_station_profile_diff import bounded_bytes


CHAIN = 'hotel-2f-worker-chain-01'
CHAIN_SHA = '28f01fdf70367bbd7732ffed417c4f036e6b31042645c1b875f6a03f2bc73b07'
WINDOW = [5940, 6040]
CAPTURES = [5850, 5995, 6040, 6180]
CONFIRM = 5960
MAIN = 0x7000000000
SAMPLE = re.compile(r'\[x0\] f([0-9]{1,5}) ([0-9a-f]{10}) x0 [0-9a-f]{1,16} lr ([0-9a-f]{1,16})')


def load_control(branch):
    label = f'hotel-2f-producer-{branch}-01'
    raw = Path(__file__).with_name(f'unified-za-{label}.json').read_bytes()
    return label, json.loads(raw), sha256(raw).hexdigest()


def profile_entries(log, entries):
    rows = defaultdict(list)
    for line in log.splitlines():
        if not line.startswith('[x0] '):
            continue
        sample = SAMPLE.fullmatch(line)
        require(sample is not None and sample[2] in entries and WINDOW[0] <= int(sample[1]) <= WINDOW[1],
                'An unsolicited function entry or out-of-window sample was logged')
        frame, entry, guest_lr = sample.groups()
        rows[entry].append((int(frame), int(guest_lr, 16)))
    return rows


def branch_profile(label, control, digest):
    path = QA / label
    completed_run(path, f'paldea-unified-za-{label}', CAPTURES)
    receipt = json.loads(bounded_bytes(path / 'receipt.json', 16 << 10))
    identity = receipt['profile_identity']
    entries = control['function_profile']['entries']
    require(receipt['global_input_or_desktop_switch'] is False and identity['control_sha256'] == digest
            and identity['frames'] == WINDOW and identity['x0_entries'] == entries, 'Private profile identity changed')
    log = bounded_bytes(path / 'game.log', 16 << 20).decode('utf-8', errors='replace').lower()
    require('[fnprof] on at frame 5940' in log and '(frames 5940-6040)' in log
            and '[input] scripted run: keyboard, mouse and controllers ignored' in log, 'Missing exact profiler and input gates')
    trace = bounded_bytes(path / 'romfs-reads.log', 4 << 20).decode('ascii').splitlines()
    reads = [index for index, row in enumerate(trace, 1) if TRACE.fullmatch(row)]
    if label.endswith('-lobby-01'):
        require(len(reads) == 1, 'Expected the complete first-floor scene in the accepted replay')
    else:
        require(not reads, 'The cancel replay unexpectedly requested the complete first-floor scene')
    counts = dict(line.split() for line in bounded_bytes(path / 'fnprof.txt', 4 << 20).decode('ascii').splitlines())
    samples = profile_entries(log, entries)
    require(all(int(counts.get(entry, 0)) == len(samples[entry]) for entry in entries), 'Target entry debug rows disagree with their profiler counts')
    return samples, reads, identity


def observations(rows):
    later = [row for row in rows if row[0] >= CONFIRM]
    return {'entries': len(rows), 'after_confirm': len(later), 'first_after_confirm_frame': min((frame for frame, _ in later), default=None),
            'main_link_return_offsets_after_confirm': sorted({f'{address - MAIN:x}' for _, address in later if MAIN <= address < MAIN + (96 << 20)})}


def main():
    first_label, first, first_sha = load_control('lobby')
    last_label, last, last_sha = load_control('stay')
    chain = pinned(QA / CHAIN / 'receipt.json', CHAIN_SHA)['hotel_2f_storage_request']['prior_signaler_wake']
    allowed = {f'{MAIN + int(row["entry_module_offset"], 16):x}' for row in chain['signaler_translated_entries'] if row['module'] == 'main'}
    entries = first['function_profile']['entries']
    require(len(set(entries)) == len(entries) == 8 and set(entries) <= allowed and first['function_profile']['frames'] == WINDOW
            and first['capture_frames'] == CAPTURES and first['input'].endswith(',5960:A:10')
            and last == first | {'label': last_label, 'input': first['input'].removesuffix(',5960:A:10') + DIFFERENCE + ',5960:A:10'},
            'Expected only the matched list choice and eight proven upstream entries')
    lobby, positive, identity = branch_profile(first_label, first, first_sha)
    stay, negative, other = branch_profile(last_label, last, last_sha)
    require(all(identity[key] == other[key] for key in ('qa_save_seed', 'seed_main_sha256', 'host_sha256', 'library_sha256')),
            'The branch profiles did not use the same copied save and stock game build')
    print(json.dumps({'chain_receipt_sha256': CHAIN_SHA, 'profile_window': WINDOW, 'same_confirm_input_frame': CONFIRM,
                      'exact_lobby_read_ordinals': {'lobby': positive, 'stay': negative},
                      'entries': [{'main_entry_module_offset': f'{int(entry, 16) - MAIN:x}',
                                   'lobby': observations(lobby[entry]), 'stay': observations(stay[entry])} for entry in entries],
                      'argument_values_inspected': False, 'typed_destination_dispatch_verified': False}), flush=True)


def self_test():
    entry = '70010c5420'
    event = f'[x0] f5962 {entry} x0 0 lr 7000100020'
    assert observations(profile_entries(event, [entry])[entry])['main_link_return_offsets_after_confirm'] == ['100020']
    try:
        profile_entries(event.replace('f5962', 'f6041'), [entry])
    except ValueError:
        print('Synthetic targeted entry and out-of-window rejection passed')
        return
    raise AssertionError('Accepted an unsolicited profile entry')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
