"""Check which native map calls occur before an accepted Academy travel dispatch."""

from argparse import ArgumentParser
from contextlib import redirect_stdout
from hashlib import file_digest, sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import run_unified_za_qa as qa
import za_academy_independent_scene as scene
import za_academy_jump_point as jump
import za_poco_map_owner_flow as flow
from za_academy_gare_dispatch import CONFIRM, SAMPLE
from za_hotel_2f_producer_links import STOCK_MAIN_SHA
from za_hotel_selected_job_value_flow import projection_word
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import (
    MAX_LOG_BYTES, MAX_PROFILE_BYTES, QA, WORK, bounded_bytes, load_control, profile_identity, read_profile,
)
from za_paldea_world_qa import sealed_receipt
from za_station_callback_gate_origin import GARE_SHA
from verify_violet_academy_plus_consumer import cached_analyzer


RUNNER_SHA = 'a54a9d07efdaea83f2b63c2c319b27a99891905df66bbd21cb72ef6a12ea9369'
HOLD_SHA = '179cb320c7e3c2bc50683872232e4c5200dbd9beb4a503e83e4cdac5fc4a78d6'
HOLD_PROFILE_SHA = 'eb0ed9731425f6e25275f595cc564ddde372840d30dab2da4ff4a7bd53c867b0'
WINDOW = (2990, 3095)
CANDIDATES = ('70006165e8', '7000616918', '7000616758', '7000616ad8')
DISPATCH, REQUEST = '700023facc', '70002461ec'
ENTRIES = (*CANDIDATES, DISPATCH, REQUEST)
RUN = 'academy-map-submit-accept-01'
ORDERED_SHA = 'e5c385aa9e6197feddb63f2012294675c66cc35b24714fb6ecbee3c1dbe0144c'
BASE = 0x7000000000
LINKS = ((0x921E08, 0x616758), (0x921E18, 0x6165E8), (0x616628, 0x616918), (0x6169C4, 0x616AD8))


def reference(arm):
    name = f'academy-gare-profile-{arm}-01'
    control, pin = load_control(WORK / f'unified-za-{name}.json')
    native = sealed_receipt(name, GARE_SHA if arm == 'accept' else HOLD_SHA)
    original = control['function_profile']
    common = profile_identity(native, control | {'qa_save_seed': None}, pin, WINDOW, entries=original['entries'])
    if tuple(original['frames']) != WINDOW or control['input'].endswith(',' + CONFIRM) != (arm == 'accept'):
        raise ValueError('The exact retained map confirmation input changed')
    return control, common


def comparable_controls():
    accept, yes_seed = reference('accept')
    hold, no_seed = reference('hold')
    if yes_seed != no_seed or accept['input'] != hold['input'] + ',' + CONFIRM:
        raise ValueError('The exact released hold must omit only the native confirmation')
    path = QA / hold['label']
    if sha256(bounded_bytes(path / 'fnprof.txt', MAX_PROFILE_BYTES)).hexdigest() != HOLD_PROFILE_SHA:
        raise ValueError('The complete released hold histogram changed')
    held = read_profile(path, WINDOW, allow_entry_samples=True)
    if any(int(entry, 16) in held for entry in ENTRIES):
        raise ValueError('A selected native entry unexpectedly occurred in the released hold')
    return accept | {'label': RUN, 'function_profile': {'frames': list(WINDOW), 'entries': list(ENTRIES)}}, yes_seed


def ordered_entries(log, counts):
    rows = [(int(frame), entry, lr) for frame, entry, lr in SAMPLE.findall(log)]
    if (any(entry not in ENTRIES or not WINDOW[0] <= frame < WINDOW[1] for frame, entry, _ in rows)
            or any(sum(key == entry for _, key, _ in rows) != counts.get(int(entry, 16), 0) for entry in ENTRIES)):
        raise ValueError('The targeted native entries and full profiler counts disagree')
    if sum(entry == REQUEST for _, entry, _ in rows) != 1:
        raise ValueError('The expected native map request outcome did not reproduce')
    dispatch = next((i for i, (_, entry, _) in enumerate(rows) if entry == DISPATCH), len(rows))
    if dispatch == len(rows):
        raise ValueError('The expected native travel dispatch did not reproduce')
    return [{'frame': frame, 'entry': entry, 'return_site': lr, 'before_first_dispatch': index < dispatch}
            for index, (frame, entry, lr) in enumerate(rows) if entry in CANDIDATES or entry == REQUEST or index == dispatch]


def replay_accepted(control, original_identity, main=qa.main, *, require_academy=True):
    label = control['label']
    root = QA / label
    if sha256(Path(qa.__file__).read_bytes()).hexdigest() != RUNNER_SHA:
        raise ValueError('The authenticated hidden runner changed')
    scratch = Path(os.environ['TEMP']).resolve(strict=True)
    if not scratch.is_relative_to(qa.P / 'scratch' / 'runs') or scratch.name != 'tmp':
        raise ValueError('Expected the private D: test-slot scratch directory')
    raw = (json.dumps(control, indent=2) + '\n').encode('utf-8')
    with TemporaryDirectory(dir=scratch, prefix='acad-map-submit-') as temporary:
        path = Path(temporary) / 'control.json'
        path.write_bytes(raw)
        with (patch.object(scene, 'JUMP_TRAVEL_RUNS', (*scene.JUMP_TRAVEL_RUNS, label)),
              patch.object(scene, 'JUMP_RUNS', (*scene.JUMP_RUNS, label)),
              patch.object(jump, 'JUMP_TRAVEL_RUNS', (*jump.JUMP_TRAVEL_RUNS, label)), redirect_stdout(StringIO())):
            if main(path) != 0:
                raise ValueError('The original hidden map control failed')
    receipt = bounded_bytes(root / 'receipt.json', 128 << 10)
    native = json.loads(receipt)
    profile = control['function_profile']
    window = tuple(profile['frames'])
    if profile_identity(native, control | {'qa_save_seed': control.get('qa_save_seed')}, sha256(raw).hexdigest(), window,
                        entries=profile['entries']) != original_identity:
        raise ValueError('The hidden control did not preserve the original host, game or signed save')
    if require_academy and native['academy_area_registry']['independent_scene']['complete_scene_paths'] != [scene.NUMBERED]:
        raise ValueError('The expected complete Academy root delivery did not reproduce')
    log = bounded_bytes(root / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace').replace('\r\n', '\n')
    counts = read_profile(root, window, allow_entry_samples=True)
    return sha256(receipt).hexdigest(), log, counts


def run():
    control, original_identity = comparable_controls()
    native_sha, log, counts = replay_accepted(control, original_identity)
    result = ordered_entries(log, counts)
    print(json.dumps({'native_receipt_sha256': native_sha, 'exact_hold_profile_sha256': HOLD_PROFILE_SHA,
                      'ordered_entries': result, 'callable_map_submit_verified': False}), flush=True)


def exact_live_links(report):
    rows = report['ordered_entries']
    candidates = [row for row in rows if row['before_first_dispatch']]
    links = tuple((int(row['return_site'], 16) - BASE - 4, int(row['entry'], 16) - BASE) for row in candidates)
    if report['exact_hold_profile_sha256'] != HOLD_PROFILE_SHA or links != LINKS or [row['frame'] for row in candidates] != [3031] * 4:
        raise ValueError('The four acceptance-only upstream edges changed')
    return links


def source():
    links = exact_live_links(released_report(f'paldea-unified-za-{RUN}', ORDERED_SHA))
    path = staged_main_path()
    before = path.stat()
    with path.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != STOCK_MAIN_SHA:
            raise ValueError('The exact original program changed')
    module, decoder, arm, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    extents = native.eh_frame_ranges()

    def decoded(start, end):
        rows = [projection_word(ins, arm) for ins in flow.first.instructions(native, decoder, start, end)]
        for row in rows:
            row['read'] = {flow.reg(name) for name in row['read']}
            row['written'] = {flow.reg(name) for name in row['written']}
        return rows

    owners = {}
    for site, target in links:
        edge = flow.first.resolve_edge(native.word, (native.lo, native.hi), site, target)
        if edge['form'] != 'direct_link':
            raise ValueError('The exact live edge is not a direct call to its observed target')
        owner, = {(start, end) for start, end in extents if start <= site < end}
        owners.setdefault(owner, []).append((site, target))
    calls = []
    for (start, end), selected in owners.items():
        if end - start <= 4096:
            calls += flow.owner_projection(decoded(start, end), start, selected)
        else:
            calls += [{'call_site': hex(site), 'live_target': hex(target),
                       'argument_reaching_definitions_scope': 'owner_outside_byte_bound'} for site, target in selected]
    regions = [(name, begin, begin + size) for name in ('rodata', 'data')
               for begin, size in [getattr(native.nso, name)]]
    for result in calls:
        target = int(result['live_target'], 16)
        ends = {end for start, end in extents if start == target and native.lo <= start < end <= native.hi}
        if len(ends) == 1 and 0 < min(ends) - target <= 1024:
            try:
                result['target_projection'] = flow.target_projection(decoded(target, min(ends)), target, regions)
            except ValueError:
                result['target_projection'] = {'status': 'bounded_target_projection_unresolved'}
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('The exact original program changed during inspection')
    print(json.dumps({'ordered_native_report_sha256': ORDERED_SHA, 'native_direct_call_projections': calls,
                      'callable_map_submit_verified': False}), flush=True)


def self_test():
    assert comparable_controls()[0]['label'] == RUN
    assert sha256(Path(qa.__file__).read_bytes()).hexdigest() == RUNNER_SHA
    entries = (CANDIDATES[0], DISPATCH, REQUEST)
    log = '\n'.join(f'[x0] f{3011 + i} {entry} x0 1 lr 2' for i, entry in enumerate(entries))
    counts = {int(entry, 16): 1 for entry in entries}
    assert [row['before_first_dispatch'] for row in ordered_entries(log, counts)] == [True, False, False]
    assert exact_live_links(released_report(f'paldea-unified-za-{RUN}', ORDERED_SHA)) == LINKS


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--source', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    self_test() if args.self_test else source() if args.source else run()
