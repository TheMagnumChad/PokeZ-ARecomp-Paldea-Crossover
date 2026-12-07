"""Find named Z-A avatar packs with exact reads in both station QA traces."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from io import BytesIO
import json
from pathlib import Path
import re

from story_avatar_catalog import PC_ASSET, RESOURCE, ZA_PLAYER_PREFIX
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index, summarize, trace_path


RUNS = ('opening-05', 'field-reload-01')
CONTROLS = ('unified-za-open-05.json', 'unified-za-field-reload-01.json')
PLAYER_TEMPLATE = 'arc/worldik_obj_templatecharacterPlayer_Player_0.trsot.trpak'
MODEL_PREFIXES = ('arc/ik_charamodel_', 'arc/charamodel_')
MODEL_TYPES = {'trmdl', 'trskl', 'trmsh', 'trmtr', 'trmbf'}
PART = re.compile(r'^arc/(?:ik_)?charamodel_pcp[0-9]{1,2}_([a-z]{3,4})[0-9]{4}(?=[_.-])')
SAMPLE_LIMIT = 24
QA_FLAGS = ('known_host_and_game_library', 'staged_romfs_mounted', 'source_romfs_unchanged',
            'fresh_private_save', 'game_render_series_complete')


def avatar_role(name):
    normalized = name.casefold()
    extension = RESOURCE.search(normalized)
    if not extension:
        return None, None, None
    kind = extension[1]
    if name == PLAYER_TEMPLATE:
        return 'player_template', kind, None
    if PC_ASSET.match(normalized) and normalized.startswith(('arc/ik_charademo_', 'arc/charademo_')):
        return 'pc_demo', kind, None
    if not normalized.startswith(MODEL_PREFIXES) or kind not in MODEL_TYPES:
        return None, kind, None
    if part := PART.match(normalized):
        return 'pc_part', kind, part[1]
    if ZA_PLAYER_PREFIX.match(normalized) or PC_ASSET.match(normalized):
        return 'pc_body_or_rig', kind, None
    if kind == 'trskl':
        return 'other_actor_skeleton', kind, None
    return None, kind, None


def compare(names, opening, reload):
    exact = [{name: row['exact_start_reads'] for name, row in trace.items() if row['exact_start_reads'] > 0}
             for trace in (opening, reload)]
    groups = defaultdict(Counter)
    samples = defaultdict(list)
    parts = defaultdict(Counter)
    for name in sorted(set(names) - {None}):
        role, kind, part = avatar_role(name)
        if role is None:
            continue
        first, second = (hits.get(name, 0) for hits in exact)
        counts = groups[role]
        counts['catalogued'] += 1
        counts['opening_exact'] += bool(first)
        counts['reload_exact'] += bool(second)
        counts['shared_exact'] += bool(first and second)
        if first and second:
            if part:
                parts[part][kind] += 1
            if role != 'other_actor_skeleton':
                row = {'pack': name, 'kind': kind, 'opening_exact_start_reads': first,
                       'reload_exact_start_reads': second}
                if part:
                    row['part_code'] = part
                samples[role].append(row)
    return {
        'exact_pack_counts': dict(zip(RUNS, map(len, exact))),
        'shared_exact_pack_count': len(exact[0].keys() & exact[1].keys()),
        'candidate_counts': dict(groups),
        'shared_pc_part_counts_by_kind': dict(parts),
        'shared_candidate_samples': {
            role: sorted(rows, key=lambda row: (row['kind'] not in {'trmdl', 'trskl'}, row['pack']))[:SAMPLE_LIMIT]
            for role, rows in samples.items()},
        'pack_payloads_read': 0,
        'equipped_part_or_rig_verified': False,
    }


def successful_run(run, receipt, frame_count):
    # The opening runner predates the explicit seed flag; the reload runner records it.
    seeded = receipt.get('seeded_qa_save', False if run == RUNS[0] else None)
    return (frame_count > 0 and receipt.get('exit_code') == 0 and receipt.get('screenshots') == frame_count
            and seeded is (run == RUNS[1]) and receipt.get('global_input_or_desktop_switch') is False
            and all(receipt.get(key) is True for key in QA_FLAGS))


def self_test():
    names = (PLAYER_TEMPLATE, 'arc/ik_charamodel_pc_basemodelp0_base.trmdl.trpak',
             'arc/ik_charamodel_pcp0_face0000_00_round.trmdl.trpak',
             'arc/ik_charamodel_pcp0_ftw0001_00_sneakers.trmdl.trpak',
             'arc/ik_charademo_pcp0_ftw0001_00_demo.tracp.trpak',
             'arc/ik_charamodel_cc_vrdrsdf_adult_a.trskl.trpak')
    starts = tuple(16 + index * 16 for index in range(len(names) + 1))

    def trace(offsets):
        fixture = BytesIO(''.join(f'arc/data.trpfs {offset:x} 4 20 0\n' for offset in offsets).encode())
        return summarize(fixture, starts, names, starts[-1])[1]

    result = compare(names, trace(starts[:-1]), trace([*starts[:3], starts[3] + 1, *starts[4:-1]]))
    assert result['shared_exact_pack_count'] == 5
    assert result['shared_pc_part_counts_by_kind'] == {'face': {'trmdl': 1}}
    assert result['candidate_counts']['pc_part'] == {
        'catalogued': 2, 'opening_exact': 2, 'reload_exact': 1, 'shared_exact': 1}
    assert result['candidate_counts']['other_actor_skeleton']['shared_exact'] == 1
    assert set(result['shared_candidate_samples']) == {'player_template', 'pc_body_or_rig', 'pc_part', 'pc_demo'}
    opening = dict.fromkeys(QA_FLAGS, True) | {
        'exit_code': 0, 'screenshots': 9, 'window_capture': False, 'global_input_or_desktop_switch': False}
    assert successful_run(RUNS[0], opening, 9)
    assert not successful_run(RUNS[0], opening | {'seeded_qa_save': True}, 9)
    assert not successful_run(RUNS[1], opening, 9)
    reload = opening | {'seeded_qa_save': True, 'screenshots': 8}
    assert successful_run(RUNS[1], reload, 8)
    assert not successful_run(RUNS[1], reload, 7)
    assert not successful_run(RUNS[1], reload | {'game_render_series_complete': False}, 8)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--report-index', choices=('01', '02'), default='01')
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print('Avatar exact-start comparison fixture passed.')
        return

    inputs = json.loads((INPUT / 'input-receipt.json').read_text(encoding='utf-8'))
    if not all(inputs.get(key) is True for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected current offline inputs')
    traces = []
    captured = {}
    for run, control_name, seed in zip(RUNS, CONTROLS, (None, RUNS[0])):
        control = json.loads(Path(__file__).with_name(control_name).read_text(encoding='utf-8'))
        if (control['label'] != run or control.get('qa_save_seed') != seed
                or control.get('supplied_save_seed') is not None or control.get('trace_reads') is not True):
            raise ValueError(f'Unexpected station control for {run}')
        qa = PRIVATE / 'unified-za-qa' / run
        receipt = json.loads((qa / 'receipt.json').read_text(encoding='utf-8'))
        frames = control['capture_frames']
        if not successful_run(run, receipt, len(frames)):
            raise ValueError(f'Expected successful station run {run}')
        for frame_no in frames:
            frame = qa / 'data/build/frames' / f'frame_{frame_no:05}.png'
            if frame.resolve(strict=True) != frame or not frame.is_file() or not frame.stat().st_size:
                raise ValueError(f'Missing native frame {frame.name} in {run}')
        captured[run] = len(frames)
        trace = trace_path(qa / 'romfs-reads.log')
        if trace != qa / 'romfs-reads.log':
            raise ValueError(f'Expected direct station trace for {run}')
        traces.append(trace)
    path = INPUT / 'za/romfs.bin'
    if path.resolve(strict=True) != path:
        raise ValueError('Expected direct staged Z-A resource image')
    starts, names, archive_size, _ = load_archive_index(path)
    runs = []
    for trace in traces:
        with trace.open('rb') as stream:
            _, reads = summarize(stream, starts, names, archive_size)
        if not any(row['exact_start_reads'] for row in reads.values()):
            raise ValueError(f'Expected exact archive reads in {trace.parent.name}')
        runs.append(reads)
    report = {'trace_runs': RUNS, 'trace_scope': 'complete runs through station gameplay',
              'native_capture_counts': captured,
              **compare(names, *runs)}
    with (INPUT / f'story-avatar-shared-trace-{args.report_index}.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(report['candidate_counts']), flush=True)


if __name__ == '__main__':
    main()
