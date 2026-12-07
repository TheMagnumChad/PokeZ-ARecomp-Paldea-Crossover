"""Stage and verify byte-identical native station or exterior assets."""

from argparse import ArgumentParser
from collections import defaultdict, deque
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_native_scene_delivery import QA, contiguous_coverage, ingredient, label, recent_digest_coverage
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, load_archive_index, trace_path, trace_rows
from violet_scene_dependencies import Archive, MAX_BYTES, MiB, _Budget, archive_members, fnv, vector
from violet_scene_stage import asset_path, source_stamp


LAYER_NAME = 'za-station-identity'
LAYER = Path('mods') / LAYER_NAME / 'romfs'
EXTERIOR_BASELINE = 'station-exit-03'
EXTERIOR_CONTROL = 'station-exit-02'
HOTEL_BASELINE = 'supplied-hotel-enter-01'
HOTEL_CONTROL = 'supplied-hotel-travel-01'
HOTEL_MEMBERS = 'paldea-unified-za-supplied-hotel-members-01'
HOTEL_MODEL = 'field/model/t1/t1_i/t1_i001/t1_i001.trmdl'
HOTEL_MODEL_SHA = '24224ab5428f29fd56c7e1701eb46e58a853302c622f34cab9068c2c2e8cca7b'
HOTEL_COLLISION = 'field/model/t1/t1_i/t1_i001/t1_i001_col.trcol'
HOTEL_MODEL_OWNER = 'arc/fieldmodelt1t1_it1_i001t1_i001_elevatordoor_wait.tranm.trpak'
BASELINES = ('station-route-04', 'field-reload-01', 'opening-05', EXTERIOR_BASELINE, HOTEL_BASELINE)
MAX_PACK = 8 * MiB
MAX_LOG = 16 * MiB
MAX_READS_PER_FILE = 256
PLACEMENT = 'paldea-unified-za-field-placement-02'
PREFERRED = ('passage_gate', 'passage_c', 'bank', 'publication', 'justice', 'cemetery', 'rouge_tower')
LIVE_FAMILIES = (('t1_ev', 't1_ev002', 't1_ev002'), ('t1_ar', 't1_ar006', 't1_ar006_02_close'),
                 ('t1_ar', 't1_ar303', 't1_ar303'))
EXTERIOR_FAMILIES = (('t1_b', 't1_b_gate_building', 't1_b_gate_building'), ('t1_b', 't1_b_gate', 't1_b_gate'))


def receipt(path):
    if path.resolve(strict=True) != path or not 0 < path.stat().st_size <= 128 * 1024:
        raise ValueError('Expected a bounded direct private receipt')
    return json.loads(path.read_text(encoding='utf-8'))


def known_pairs():
    report = receipt(PRIVATE / 'runs' / PLACEMENT / 'child.log')
    if not report['source_unchanged'] or report['identity_mode'] != 'exact_member_keys':
        raise ValueError('Expected verified station placement catalogue metadata')
    source, = (row for row in report['members'] if row['member_hash'] == '28f625d57d8fbaca')
    if not source['exact_source_owner_verified']:
        raise ValueError('Placement source owner is unverified')
    names = {row['literal_path']: row['catalogue_owner_pack'] for row in source['catalogue_verified_resource_strings']}
    for suffix in PREFERRED:
        stem = f't1_b_{suffix}'
        folder = f'field/model/t1/t1_b/{stem}'
        model, collision = f'{folder}/{stem}.trmdl', f'{folder}/{stem}_col.trcol'
        if model in names and names[model] == names.get(collision):
            yield {'model': model, 'collision': collision, 'pack': names[model]}


def live_candidates(families=LIVE_FAMILIES):
    for group, folder, model in families:
        prefix = f'field/model/t1/{group}/{folder}'
        pack = 'arc/' + (prefix + f'/{model}.trmdl').replace('/', '') + '.trpak'
        collisions = tuple(dict.fromkeys(f'{prefix}/{stem}_col.trcol' for stem in (model, folder)))
        yield {'model': f'{prefix}/{model}.trmdl', 'collision_candidates': collisions, 'pack': pack}


def hotel_model_candidate(report, *, with_collision=False):
    expected = {'room_model': HOTEL_MODEL}
    if with_collision:
        expected['room_collision_hint'] = HOTEL_COLLISION
    for role, path in expected.items():
        row, = (row for row in report['candidate_rows'] if row['role'] == role)
        if ((row['logical_path'], row['member_hash'], row['unique_owner'], row['matching_directory_rows'])
                != (path, f'{fnv(path):016x}', HOTEL_MODEL_OWNER, 1)
                or not row['owner_pack_archive_overlap_on_entry'] or row['owner_pack_archive_overlap_outside']):
            raise ValueError(f'Expected the exact Hotel Z {role} owner from the entry trace')
    return {'model': HOTEL_MODEL, 'collision_candidates': (HOTEL_COLLISION,) if with_collision else (),
            'pack': HOTEL_MODEL_OWNER}


def archive_reads(run, archive_size):
    reads = []
    with trace_path(QA / run / 'romfs-reads.log').open('rb') as stream:
        for ordinal, (path, offset, width, millis) in enumerate(trace_rows(stream), 1):
            if path == PACK_ARCHIVE.encode() and width and offset + width <= archive_size:
                reads.append((ordinal, offset, offset + width, millis))
    return reads


def covered_member(reads, start, width):
    end = start + width
    overlaps = [(ordinal, max(start, at) - start, min(end, stop) - start, millis)
                for ordinal, at, stop, millis in reads if at < end and stop > start]
    if contiguous_coverage((a, b) for _, a, b, _ in overlaps) != width:
        return []
    return [{'ordinal': ordinal, 'millis': millis, 'member_bytes_in_read': b - a}
            for ordinal, a, b, millis in overlaps]


def member_coverage(archive, pack, logical, reads):
    data, reader, members = archive.read_pack(pack)
    key = fnv(logical)
    if key not in members:
        return None
    width, relative = vector(reader.table(members[key]), 4, 1, len(data))
    if not width:
        return None
    start = archive.packs[fnv(pack)][0] + relative
    covered = covered_member(reads, start, width)
    return {'archive_offset': start, 'encoded_size': width, 'baseline_reads': covered} if covered else None


def pack_was_read(interval, reads):
    if interval is None:
        return False
    start, width = interval
    return any(at < start + width and stop > start for _, at, stop, _ in reads)


def pick_assets(archive, candidates, pack_intervals, reads, allow_model_only, model_only=False):
    one_model = None
    for row in candidates:
        model, pack = row['model'], row['pack']
        if not pack_was_read(pack_intervals.get(pack), reads):
            continue
        model_spans = member_coverage(archive, pack, model, reads)
        if model_spans is None:
            continue
        if model_only:
            return row, {model: model_spans}, None
        if one_model is None:
            one_model = (row, {model: model_spans}, None)
        for collision in row['collision_candidates']:
            collision_spans = member_coverage(archive, pack, collision, reads)
            if collision_spans:
                return row, {model: model_spans, collision: collision_spans}, collision
    if allow_model_only and one_model is not None:
        return one_model
    raise ValueError('No exact eligible asset passed complete encoded-byte coverage in the selected native baseline')


def stage(args):
    baseline = receipt(QA / args.baseline / 'receipt.json')
    if (baseline['exit_code'] != 0 or not baseline['known_host_and_game_library']
            or not baseline['game_render_series_complete'] or not baseline['source_romfs_unchanged']
            or (args.baseline != 'opening-05' and not baseline['seeded_qa_save'])):
        raise ValueError('Expected a complete native route baseline')
    inputs = receipt(INPUT / 'input-receipt.json')
    if not all(inputs[key] for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected current offline input receipt')
    source = INPUT / 'za/romfs.bin'
    before = source_stamp(source)
    exterior = args.baseline == EXTERIOR_BASELINE
    hotel = args.baseline == HOTEL_BASELINE
    held_run = HOTEL_CONTROL if hotel else EXTERIOR_CONTROL if exterior else None
    if hotel:
        if args.allow_model_only:
            raise ValueError('Hotel Z requires an explicit choice of the pair or the model-only control')
        candidates = [hotel_model_candidate(receipt(PRIVATE / 'runs' / HOTEL_MEMBERS / 'child.log'),
                                            with_collision=not args.model_only)]
    elif exterior:
        candidates = list(live_candidates(EXTERIOR_FAMILIES))
    else:
        candidates = [{**row, 'collision_candidates': (row['collision'],)} for row in known_pairs()]
        if args.baseline != 'opening-05':
            candidates.extend(live_candidates())
    starts, names, archive_size, _ = load_archive_index(source)
    selected_names = {row['pack'] for row in candidates}
    intervals = {name: (at, starts[i + 1] - at) for i, (at, name) in enumerate(zip(starts, names))
                 if name in selected_names and 0 < starts[i + 1] - at <= MAX_PACK}
    routed = archive_reads(args.baseline, archive_size)
    held = archive_reads(held_run, archive_size) if held_run else []
    if hotel and (not held or HOTEL_MODEL_OWNER not in intervals
                  or pack_was_read(intervals[HOTEL_MODEL_OWNER], held)):
        raise ValueError('Expected the bounded Hotel Z owner pack to be absent from the outside control')
    if exterior:
        candidates.sort(key=lambda row: pack_was_read(intervals.get(row['pack']), held))
    budget = _Budget()
    budget.deadline = monotonic() + 12
    payloads = {}
    with source.open('rb') as stream:
        archive = Archive(source, stream, budget)
        picked, spans, collision = pick_assets(archive, candidates, intervals, routed, args.allow_model_only,
                                              args.model_only)
        model, pack = picked['model'], picked['pack']
        keys = {fnv(path) for path in spans}
        owners = archive_members(source, before[0], keys, budget)
        if len(keys) != len(spans) or any(owners[key] != [pack] for key in keys):
            raise ValueError('Expected exact uniquely owned native archive members')
        pairs = [{'model': model, 'collision': collision, 'pack': pack}] if collision else []
        first = min(row['ordinal'] for span in spans.values() for row in span['baseline_reads'])
        result = {'kind': 'za_station_asset_identity', 'baseline_run': args.baseline, 'pairs': pairs, 'files': [],
                  'delivery_mode': 'pair' if collision else 'model_only',
                  'pair_relationship': ('placement_catalogue' if 'collision' in picked else 'same_family_and_owner')
                                       if collision else None,
                  'held_control_run': held_run,
                  'owner_pack_observed_in_held_control': pack_was_read(intervals.get(pack), held) if held_run else None,
                  'suggested_recent_dump_at': first + 10,
                  'source_romfs_unchanged': True, 'visibility_verified': False}
        for logical, evidence in spans.items():
            entry, payload = archive.member(pack, fnv(logical), decode=True)
            if entry is None or not payload:
                raise ValueError('Exact requested asset was not decodable within member limits')
            digest = sha256(payload).hexdigest()
            if hotel and logical == HOTEL_MODEL and digest != HOTEL_MODEL_SHA:
                raise ValueError('Hotel Z model differs from the verified native delivery')
            relative = LAYER / asset_path(logical)
            payloads[relative] = payload
            result['files'].append({'logical_path': logical, 'relative_file': relative.as_posix(),
                                    'sha256': digest, 'size': len(payload),
                                    'source_pack': pack, 'member_hash': entry['member_hash'], **evidence})
    if before != source_stamp(source):
        raise ValueError('Native source changed during preparation')
    root = ingredient(args.ingredient)
    root.mkdir(parents=True)
    for relative, payload in payloads.items():
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write(payload)
    with (root / 'receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'ingredient': args.ingredient, 'baseline_run': args.baseline, 'loose_files_staged': len(payloads),
                      'delivery_mode': result['delivery_mode'],
                      'suggested_recent_dump_at': result['suggested_recent_dump_at']}), flush=True)


def staged_pair(name):
    root = ingredient(name)
    manifest = receipt(root / 'receipt.json')
    if manifest['kind'] != 'za_station_asset_identity' or not manifest['source_romfs_unchanged']:
        raise ValueError('Expected native station identity ingredient')
    rows = manifest['files']
    mode = manifest.get('delivery_mode', 'pair')
    if mode == 'pair':
        pair, = manifest['pairs']
        model, collision = pair['model'], pair['collision']
        pack = pair['pack']
        if (not model.endswith('.trmdl') or not collision.endswith('.trcol')
                or len(rows) != 2 or {row['logical_path'] for row in rows} != {model, collision}):
            raise ValueError('Expected the two distinct paired native files')
    elif mode == 'model_only' and not manifest['pairs'] and len(rows) == 1 and rows[0]['logical_path'].endswith('.trmdl'):
        pack = rows[0]['source_pack']
    else:
        raise ValueError('Unexpected station identity delivery mode')
    payloads = {}
    for row in rows:
        logical = asset_path(row['logical_path'])
        relative = LAYER / logical
        origin = root / relative
        if (row['relative_file'] != relative.as_posix() or origin.resolve(strict=True) != origin
                or not 0 < origin.stat().st_size == row['size'] <= MAX_BYTES
                or row['source_pack'] != pack or row['member_hash'] != f'{fnv(logical):016x}'):
            raise ValueError('Unexpected staged station file identity')
        payload = origin.read_bytes()
        if sha256(payload).hexdigest() != row['sha256']:
            raise ValueError('Station ingredient file digest mismatch')
        payloads[logical] = payload
    return manifest, payloads


def mount(name, data):
    if (data.name != 'data' or data.parent.parent != QA or data.resolve(strict=True) != data
            or (data / 'mods').exists()):
        raise ValueError('Expected fresh direct private QA data without layers')
    manifest, payloads = staged_pair(name)
    for logical, payload in payloads.items():
        target = data / LAYER / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(payload)
    return manifest


def joint_window(events, lengths):
    window = deque()
    for ordinal, path, start, size in events:
        window.append((ordinal, path, start, size))
        while ordinal - window[0][0] >= 24:
            window.popleft()
        if all(contiguous_coverage((at, min(at + width, length)) for _, name, at, width in window if name == logical)
               == length for logical, length in lengths.items()):
            return ordinal + min(5, 23 - (ordinal - window[0][0]))
    return None


def verify(args):
    manifest, payloads = staged_pair(args.ingredient)
    run = QA / args.run
    if run.resolve(strict=True) != run:
        raise ValueError('Expected a direct private station QA run')
    native = receipt(run / 'receipt.json')
    log_path = run / 'game.log'
    if log_path.resolve(strict=True) != log_path or not 0 < log_path.stat().st_size <= MAX_LOG:
        raise ValueError('Expected bounded direct private game log')
    log = log_path.read_text(encoding='utf-8', errors='replace')
    mounted = (f'[fs] mod: {LAYER_NAME} (' in log and
               f"[fs] arc/data.trpfd: {len(payloads)} files the mods have taken out of the packs' list" in log and
               '[fs] ERROR:' not in log)
    run_ok = (native['exit_code'] == 0 and native['known_host_and_game_library'] and
              native['game_render_series_complete'] and native['source_romfs_unchanged'])
    lengths = {path: len(data) for path, data in payloads.items()}
    allowed = {path.encode('ascii'): path for path in lengths}
    reads = defaultdict(list)
    events = []
    with trace_path(run / 'romfs-reads.log').open('rb') as stream:
        for ordinal, (path, start, size, _) in enumerate(trace_rows(stream), 1):
            logical = allowed.get(path)
            if logical is None or not size or start >= lengths[logical]:
                continue
            if len(reads[logical]) >= MAX_READS_PER_FILE:
                raise ValueError('File exceeded the bounded trace limit')
            reads[logical].append((ordinal, start, size))
            if start + size <= ((lengths[logical] + 15) & ~15):
                events.append((ordinal, logical, start, size))
    items = []
    for row in manifest['files']:
        logical = row['logical_path']
        target = run / 'data' / row['relative_file']
        data = payloads[logical]
        if (target.resolve(strict=True) != target or target.stat().st_size != len(data) or target.read_bytes() != data):
            raise ValueError('Mounted station file differs from the staged archive member')
        events_for_file = reads[logical]
        covered, mismatch = recent_digest_coverage(log, logical, data, {(at, size) for _, at, size in events_for_file})
        traced = contiguous_coverage((at, min(at + size, len(data))) for _, at, size in events_for_file)
        complete = bool(mounted and run_ok and events_for_file and covered == len(data) and not mismatch)
        items.append({'logical_path': logical, 'sha256': row['sha256'], 'size': len(data),
                      'exact_requested': bool(events_for_file), 'first_read_ordinal': events_for_file[0][0] if events_for_file else None,
                      'covered_bytes': covered, 'traced_bytes': traced, 'runtime_complete': complete,
                      'runtime_digest_mismatch': mismatch})
    joint_reads = all(row['exact_requested'] for row in items)
    joint_bytes = joint_reads and all(row['runtime_complete'] for row in items)
    result = {'kind': 'za_station_asset_identity_runtime', 'ingredient': args.ingredient, 'run': args.run,
              'baseline_run': manifest['baseline_run'], 'overlay_mounted': mounted,
              'native_run_verified': run_ok, 'files': items,
              'delivery_mode': manifest.get('delivery_mode', 'pair'),
              'pairs': [{**pair, 'joint_exact_reads': joint_reads, 'joint_complete_runtime_bytes': joint_bytes}
                        for pair in manifest['pairs']],
              'suggested_joint_recent_dump_at': joint_window(events, lengths), 'native_exit_code': native['exit_code'],
              'completed_native_render_series': native['game_render_series_complete'], 'visibility_verified': False}
    with (run / 'station-asset-read-report.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'delivery_mode': result['delivery_mode'], 'all_staged_assets_requested': joint_reads,
                      'same_run_asset_bytes_verified': joint_bytes,
                      'suggested_joint_recent_dump_at': result['suggested_joint_recent_dump_at']}), flush=True)
    return 0 if joint_bytes else 1


def main():
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='command', required=True)
    prep = modes.add_parser('stage')
    prep.add_argument('--ingredient', type=label, required=True)
    prep.add_argument('--baseline', choices=BASELINES, default=BASELINES[0])
    mode = prep.add_mutually_exclusive_group()
    mode.add_argument('--allow-model-only', action='store_true')
    mode.add_argument('--model-only', action='store_true')
    check = modes.add_parser('verify')
    check.add_argument('--ingredient', type=label, required=True)
    check.add_argument('--run', type=label, required=True)
    args = parser.parse_args()
    return stage(args) if args.command == 'stage' else verify(args)


if __name__ == '__main__':
    raise SystemExit(main())
