"""Name five exact archive intervals shared by the two original Violet yard runs."""

from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
import re

from violet_poco_path_owner_delta import BASELINES, INTERIOR, frame_stamp, read_control
from violet_retained_field_owners import (IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, READ_COUNT, RUN, STOCK_BUILD_ID,
                                          TRACE_CAP, TRACE_SHA, bounded, fingerprints, json_input, require, trace_rows)
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


EXIT = 'bedroom-route-opening-exterior-01'
YARD = 'bedroom-route-rotom-yard-move-01'
BATTLE = 'bedroom-route-retained-poco-trail-01'
SUMMARY = 'bedroom-route-retained-sprigatito-summary-01'
PINNED = {
    EXIT: ('58630d743723aba1ef21516348f4fee0e59e2c9af316f4d4318e397b85fca190',
           '8747cb3adf6ec537a9fe7079caa690304d73a1de390c0ed5bb3e779af351766b', 1159,
           'bedroom-route-gear-living-room-scene-01'),
    YARD: ('bdf8db2f7d8a9d9c21ae5ed1304cdfa582c54b3629c6622f03ad0fa1275ca76e',
           '86c8714044ff764cf9309ff3598979ac70607a4376aec8c1bace52e8ee2e7f95', 1154,
           'bedroom-route-opening-rotom-handoff-01'),
    BATTLE: ('bcf7249e1b6d02fef56c3a6aa3094747c3d98916c98d642f9fc0d3c714030bfd',
             'f96294f77476219340d118ee374bfc137dd01365511d7fd9a036552e2d8352cb', 1300, 'retained-violet-profile'),
    SUMMARY: ('c46bd797c0117cbbf982e85910f3e8fb8c1e423fbdcc6d46a979f09fbfbef581',
              '53e919d3ea56d4c24fd393e5efa8416f129e6d5a3604180cdd7dc7d8c3b38b39', 1336, 'retained-violet-profile'),
}
FRAMES = {
    EXIT: (('f04380.png', 'b4802f9ec1b3c0147733d53fa92f6e43e66def72ea26b28f717b12ab2ca618be'),
           ('f04680.png', 'f50d92cce15527bcce1023c89694ca9ecf1e842ee03e0d777c846e8d638cb10b')),
    YARD: (('f01980.png', '92f402d6fbf32b960ef16d1f262464c8ec2f679192cfbecbf9757f0e99ca5959'),
           ('f06480.png', '4f2c4a2b08d61f4f272b4611396659395cb4081fc6230e0f6647a5e9524f2304')),
}
EXPECTED = [(5756102784, 3853920), (7548792832, 2393728), (7717159104, 203232),
            (1668936000, 203248), (3459240496, 203216)]
SHARED_POKEMON_CONTEXT = EXPECTED[2]
NAME = re.compile(r'arc/[A-Za-z0-9_.\/-]{1,220}\.(?P<suffix>[a-z0-9]{1,12})\.trpak')


def checked_rows(directory, digest, count):
    trace, stat = bounded(directory / 'romfs-reads.log', TRACE_CAP)
    rows = list(trace_rows(BytesIO(trace)))
    require(sha256(trace).hexdigest() == digest and len(rows) == count, 'yard_native_trace_digest_or_count_changed')
    require(all(subject == PACK_ARCHIVE.encode('ascii') and start >= 0 and width > 0
                for subject, start, width, _ in rows), 'yard_native_trace_subject_or_range_changed')
    return [(ordinal, start, width, millis) for ordinal, (_, start, width, millis) in enumerate(rows, 1)], stat


def checked_replay(label, pin, retained):
    receipt_hash, trace_hash, count, checkpoint = pin
    directory = PROBE / 'qa' / label
    raw, _ = bounded(directory / 'receipt.json', 64 * 1024)
    require(sha256(raw).hexdigest() == receipt_hash, 'yard_pinned_native_receipt_changed')
    receipt = json.loads(raw)
    job = 'paldea-violet-reference-' + label.removeprefix('bedroom-route-')
    completion = json_input(PRIVATE / 'runs' / job / 'profile.json')
    require((completion['label'], completion['status'], completion['exit_code']) == (job, 'passed', 0)
            and completion['lease_released'] is True and completion['all_children_exited'] is True
            and receipt['kind'] == 'violet_native_reference_bedroom_route' and receipt['checkpoint'] == checkpoint
            and receipt['launcher_build'] == retained['launcher_build'] == STOCK_BUILD_ID
            and receipt['bound_sha256']['source_romfs_index'] == retained['bound_sha256']['source_romfs_index']
            and receipt['global_input_or_desktop_switch'] is False and receipt['fresh_private_profile'] is False
            and all(receipt[key] is True for key in ('passed', 'complete_capture_series', 'source_checkpoint_unchanged',
                    'romfs_stamp_unchanged', 'romfs_mounted', 'hardware_input_disabled', 'script_unchanged'))
            and receipt['archive_trace'] == {'successful_reads': count, 'trace_sha256': trace_hash,
                                            'probe_sha256': retained['archive_trace']['probe_sha256']},
            'yard_pinned_native_replay_witness_changed')
    rows, stat = checked_rows(directory, trace_hash, count)
    return receipt, rows, stat


def checked_route(label, retained):
    receipt, rows, stat = checked_replay(label, PINNED[label], retained)
    if label in (SUMMARY, BATTLE):
        require(receipt['retained_seed_sha256'] == retained['retained_seed_sha256'], 'yard_pokemon_control_seed_changed')
    if label == EXIT:
        require(receipt['baseline']['run'] == INTERIOR and receipt['baseline']['receipt_sha256'] == BASELINES[INTERIOR][4],
                'yard_first_exit_indoor_baseline_changed')
    directory = PROBE / 'qa' / label
    birth = getattr(stat, 'st_birthtime_ns', stat.st_ctime_ns)
    cuts = [(frame_stamp(directory, receipt, witness) - birth) // 1_000_000 for witness in FRAMES.get(label, ())]
    require(not cuts or 0 < cuts[0] < cuts[1] < 120_000, 'yard_coarse_frame_cut_outside_bound')
    return rows, cuts


def range_keys(rows):
    return {(offset, width) for _, offset, width, _ in rows}


def between(rows, cuts):
    return [row for row in rows if cuts[0] < row[3] <= cuts[1]]


def shortlist(exit_rows, exit_cuts, yard_rows, yard_cuts, controls):
    pre = [row for rows, cuts in ((exit_rows, exit_cuts), (yard_rows, yard_cuts)) for row in rows if row[3] <= cuts[0]]
    arrivals = range_keys(between(exit_rows, exit_cuts)) & range_keys(between(yard_rows, yard_cuts))
    return arrivals - range_keys(pre) - range_keys(controls), pre


def overlap_count(rows, start, stop):
    return sum(at < stop and start < at + width for _, at, width, _ in rows)


def owner_result(key, starts, names, extent, exit_rows, yard_rows, controls):
    start, length = key
    end = start + length
    require(0 <= start < end <= extent, 'yard_exact_trace_range_outside_archive')
    index = bisect_right(starts, start) - 1
    owner, indexed = None, None
    if 0 <= index < len(names) and end <= starts[index + 1]:
        owner, indexed = names[index], (starts[index], starts[index + 1])
    parsed = NAME.fullmatch(owner) if owner is not None else None
    matched = ({label: overlap_count(rows, *indexed) for label, rows in controls.items()} if indexed else {})
    return {'exact_read_range': key, 'contained_owner': owner, 'owner_suffix': parsed['suffix'] if parsed else None,
            'whole_named_owner_in_both_replays': bool(owner and indexed == (start, end)),
            'opening_exit_occurrences': [row for row in exit_rows if row[1:3] == key],
            'post_rotom_occurrences': [row for row in yard_rows if row[1:3] == key],
            'read_overlaps_by_negative_control': matched,
            'owner_interval_untouched_in_controls': bool(owner and not any(matched.values()))}


def main():
    retained = fingerprints()
    inside_raw, _ = read_control(INTERIOR, retained)
    inside = [(n, at, size, ms) for n, (_, at, size, ms) in enumerate(inside_raw, 1)]
    poco, _ = checked_rows(RUN, TRACE_SHA, READ_COUNT)
    exit_rows, exit_cuts = checked_route(EXIT, retained)
    yard_rows, yard_cuts = checked_route(YARD, retained)
    battle, _ = checked_route(BATTLE, retained)
    summary, _ = checked_route(SUMMARY, retained)
    choices, pre = shortlist(exit_rows, exit_cuts, yard_rows, yard_cuts, inside + poco)
    require(choices == set(EXPECTED) and choices & range_keys(battle) == choices & range_keys(summary) == {SHARED_POKEMON_CONTEXT},
            'yard_five_interval_or_pokemon_context_delta_changed')
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, extent, _ = load_archive_index(IMAGE)
    controls = {INTERIOR: inside, 'retained_poco_idle': poco, 'pre_exit_or_continue': pre, BATTLE: battle, SUMMARY: summary}
    named = [owner_result(key, starts, names, extent, between(exit_rows, exit_cuts),
                          between(yard_rows, yard_cuts), controls) for key in EXPECTED]
    require(source_stamp(IMAGE) == before, 'yard_original_romfs_changed')
    print(json.dumps({'exact_repeated_ranges': named, 'coarse_png_write_windows_ms': {EXIT: exit_cuts, YARD: yard_cuts},
                      'known_repeated_pokemon_context_range': SHARED_POKEMON_CONTEXT,
                      'pack_payloads_opened': 0, 'model_role_or_actual_player_tile_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_opening_yard_owner_join_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
