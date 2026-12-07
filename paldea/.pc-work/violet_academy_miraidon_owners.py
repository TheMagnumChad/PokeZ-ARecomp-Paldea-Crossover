"""Join reviewed Violet mount windows to named archive intervals."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys

from violet_academy_lobby_entry_owners import CHECKPOINT as ACADEMY_COURTYARD, CHECKPOINT_SHA as COURTYARD_RECEIPT_SHA
from violet_scene_dependencies import _Budget, archive_members, fnv
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import extent, frame_stamp, named_owners
from violet_reference_crossover import EXPECTED, TERA
from violet_scene_enrollment_attribution import (
    IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, STOCK_BUILD_ID, VIOLET, bounded, capture_name, json_input, require,
    select_cuts, trace_rows,
)
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


FOOT, MOUNT = 'resume-academy-courtyard-01', 'bedroom-route-academy-miraidon-01'
FOOT_SHA = 'a8164ecd9c817c4fc0bbca8a9c7fcd6caf032aa619fe2e38cf2d08d6d592482c'
MOUNT_SHA = 'b71d94edfb25505b3f5ca420a471e90699f4c8ce1a695ae60b99c0d42f9f7578'
FOOT_FRAME_SHA = '2d0a34dff227f7c4a32aad88a904b79142026e350b26f12d7b1d137ed98d3b36'
MOUNT_FRAMES = {
    3780: 'ae0dfbfe44308335f9e51080abb31da78433bf2e7bc5d0e8c491cc333d6858a6',
    4080: '7768cd48b96ed16bd5b8ad49b0cfb72d109a957619a4f77d5a4f6f4f728936d6',
    4680: '0cb03cc651a89c97d340c6a287be3fe45ea36fa03e01e8239069cc01f795022a',
    5280: 'bd49e8de2b4bfbe44616956bb9a30b54e92a86bb1fcde211b3a86c0eea4e6be8',
}
CONTROLS = [(2100, 'A'), (3900, 'PLUS'), (4550, 'LSTICK 0 28000'), (5050, 'PLUS')]
MOTION_TYPES = {'tranm', 'tracp', 'tracl', 'tracn', 'tracs', 'tracm', 'trmdt'}
MODEL_TYPES = {'trmdl', 'trskl', 'trmsh', 'trmbf'}
MOVING_TYPES = {'tranm', 'tracp', 'trskl'}
STATIONARY_FRAMES, MOVING_FRAMES = (3780, 4080), (4080, 4680)
OWNER = re.compile(r'arc/(?P<stem>[a-z0-9_/.-]{1,220})\.(?P<suffix>[a-z0-9]{1,12})\.trpak')
RESIDENT_MEMBER = 'pokemon/data/pm1007/pm1007_11_00/pm1007_11_00_base.trmdt'
RESIDENT_OWNER = 'arc/' + RESIDENT_MEMBER.replace('/', '') + '.trpak'


def replay(label, digest, kind, count, expected, probe, *, checkpoint=ACADEMY_COURTYARD):
    path = PROBE / 'qa' / label
    raw, _ = bounded(path / 'receipt.json', 64 * 1024)
    require(sha256(raw).hexdigest() == digest, 'academy_mount_reviewed_run_receipt_changed')
    receipt = json.loads(raw)
    job = f'paldea-violet-reference-{label.removeprefix("bedroom-route-")}'
    slot = json_input(PRIVATE / 'runs' / job / 'profile.json')
    require((slot['label'], slot['status'], slot['exit_code']) == (job, 'passed', 0)
            and slot['lease_released'] is True and slot['all_children_exited'] is True
            and (receipt['kind'], receipt['checkpoint'], receipt['launcher_build']) == (kind, checkpoint, STOCK_BUILD_ID)
            and receipt['global_input_or_desktop_switch'] is False
            and all(receipt[key] is True for key in ('passed', 'source_checkpoint_unchanged', 'complete_capture_series',
                    'hardware_input_disabled', 'script_unchanged', 'romfs_index_verified', 'romfs_mounted', 'romfs_stamp_unchanged'))
            and receipt['launch_command'][1::2] == ['--exefs', '--romfs', '--profile']
            and tuple(map(Path, receipt['launch_command'][::2])) == (PROBE / 'totk.exe', VIOLET / 'exefs', IMAGE.parent, path / 'profile')
            and receipt['observed_inputs'] == [{'input': key, 'tick': tick, 'present': tick} for tick, key in expected],
            'academy_mount_native_checkpoint_or_delivered_control_changed')
    trace = receipt['archive_trace']
    data, stat = bounded(path / 'romfs-reads.log', 256 * 1024)
    rows = list(trace_rows(BytesIO(data)))
    require(sha256(data).hexdigest() == trace['trace_sha256'] and trace['probe_sha256'] == probe['probe_sha256']
            and len(rows) == trace['successful_reads'] == count < probe['max_rows']
            and all(subject == PACK_ARCHIVE.encode('ascii') and width > 0 for subject, _, width, _ in rows),
            'academy_mount_archive_trace_changed')
    return path, receipt, rows, stat


def controls(*, moving=False):
    probe = json_input(PROBE / 'receipt.json')
    version = json_input(TERA / EXPECTED)
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'],
             version['title_id'], version['display_version'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True, '01008F6008C5E000', '4.0.0'),
            'academy_mount_native_reference_version_changed')
    foot_path, foot_report, foot, _ = replay(FOOT, FOOT_SHA, 'violet_native_reference_resume_academy_courtyard', 956, CONTROLS[:1], probe)
    mount_path, mount_report, mounted, stat = replay(MOUNT, MOUNT_SHA, 'violet_native_reference_bedroom_route', 1120, CONTROLS, probe)
    baseline = mount_report['baseline']
    checkpoint, _ = bounded(PROBE / 'qa' / ACADEMY_COURTYARD / 'receipt.json', 64 * 1024)
    require(sha256(checkpoint).hexdigest() == COURTYARD_RECEIPT_SHA
            and (baseline['run'], baseline['receipt_sha256'], baseline['frame'], baseline['frame_sha256'], baseline['checkpoint'])
            == (FOOT, FOOT_SHA, 3780, FOOT_FRAME_SHA, ACADEMY_COURTYARD)
            and foot_report['bound_sha256'] == mount_report['bound_sha256'] and foot_report['scheduled_inputs'] == ['2100 A 10']
            and mount_report['scheduled_inputs'] == ['2100 A 10', '3900 PLUS 10', '4550 LSTICK 0 28000 100', '5050 PLUS 10']
            and 3780 < CONTROLS[1][0] < 4080 < CONTROLS[2][0], 'academy_mount_matched_foot_baseline_changed')
    frame_stamp(foot_path, foot_report, (capture_name(3780), FOOT_FRAME_SHA))
    stamps = {frame: frame_stamp(mount_path, mount_report, (capture_name(frame), digest)) for frame, digest in MOUNT_FRAMES.items()}
    birth = getattr(stat, 'st_birthtime_ns', stat.st_ctime_ns if os.name == 'nt' else None)
    reviewed = MOVING_FRAMES if moving else STATIONARY_FRAMES
    cuts = select_cuts(list(reviewed), stamps, birth, None, reviewed[0])
    if moving:
        require(reviewed[0] < CONTROLS[2][0] < CONTROLS[2][0] + 100 <= reviewed[1] < CONTROLS[3][0]
                and cuts == [72735, 82841] and sum(cuts[0] < row[3] <= cuts[1] for row in mounted) == 38,
                'academy_mount_exact_motion_window_or_delivered_input_changed')
    return foot, mounted, cuts, mount_report['bound_sha256']['source_romfs_index']


def candidates(foot, mounted, starts, names, width, cuts, *, moving=False):
    lower, upper = cuts
    require(all(offset + count <= width for _, offset, count, _ in foot), 'academy_mount_foot_extent_outside_archive')
    named, _ = named_owners(mounted, starts, names, width, upper)
    prior = [row for row in mounted if row[3] <= lower]
    exclusion = [(i, at, size, ms) for i, (_, at, size, ms) in enumerate(foot + prior, 1)]
    found = []
    for (name, start, end), group in named.items():
        parsed = OWNER.fullmatch(name.casefold() if moving else name)
        if not parsed:
            continue
        stem, suffix = parsed['stem'], parsed['suffix']
        if moving:
            if suffix not in MOVING_TYPES:
                continue
        elif not (suffix in MODEL_TYPES | MOTION_TYPES and (
                stem.startswith(('pokemon', 'chara', 'pc', 'player', 'motion', 'anim'))
                or any(word in stem for word in ('ride', 'riding', 'mount')))):
            continue
        window = [row for row in group if lower < row[2] <= upper]
        if not window or overlap_count(exclusion, start, end):
            continue
        coverage = extent(window, start, end)
        if moving:
            whole = [ordinal for lo, hi, _, ordinal in window if (lo, hi) == (start, end)]
            if not whole:
                continue
            coverage['exact_whole_read_ordinals'] = whole
        if coverage['indexed_prefix_read_bytes'] == end - start:
            found.append({'owner': name, 'archive_interval_start': start, 'resource_suffix': suffix, **coverage})
    return sorted(found, key=lambda row: row['first_read_ordinal'])


def main(*, moving=False):
    foot, mounted, cuts, index_sha = controls(moving=moving)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == index_sha, 'academy_mount_source_romfs_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    found = candidates(foot, mounted, starts, names, width, cuts, moving=moving)
    require(source_stamp(IMAGE) == before, 'academy_mount_original_romfs_changed')
    report = {
        'kind': 'violet_academy_mounted_moving_index_join' if moving else 'violet_academy_stationary_mount_index_join',
        'title_display_version': '4.0.0', 'foot_receipt_sha256': FOOT_SHA, 'mount_receipt_sha256': MOUNT_SHA,
        'exact_manual_checkpoint_receipt_sha256': COURTYARD_RECEIPT_SHA, 'coarse_png_write_window_ms': cuts,
        ('reviewed_mounted_movement_frames' if moving else 'reviewed_foot_to_mounted_frames'): MOVING_FRAMES if moving else STATIONARY_FRAMES,
        'foot_trace_rows_excluded': len(foot),
        ('same_run_pre_movement_rows_excluded' if moving else 'same_run_pre_mount_rows_excluded'): sum(row[3] <= cuts[0] for row in mounted),
        ('moving_window_trace_rows' if moving else 'stationary_window_trace_rows'): sum(cuts[0] < row[3] <= cuts[1] for row in mounted),
        ('whole_new_skeleton_or_motion_owner_count' if moving else 'fully_covered_new_model_or_motion_owner_count'): len(found),
        'owner_interval_witnesses': found, 'rider_animation_or_socket_binding_verified': False, 'pack_payloads_opened': 0,
    }
    if moving:
        report.update(accepted_owner_suffixes=sorted(MOVING_TYPES), forward_input_frame=CONTROLS[2][0],
                      forward_input_duration_frames=100, foot_control_has_matched_motion=False)
    print(json.dumps(report, separators=(',', ':'), allow_nan=False), flush=True)


def resident_reads(rows, start, stop, cuts):
    contained = [(offset, offset + size, millis, ordinal) for ordinal, (_, offset, size, millis) in enumerate(rows, 1)
                 if start <= offset < offset + size <= stop]
    exact = [{'ordinal': ordinal, 'observer_ms': millis,
              'phase': next((label for limit, label in cuts if millis <= limit), 'after_reviewed_mounted_idle')}
             for lo, hi, millis, ordinal in contained if (lo, hi) == (start, stop)]
    covered = extent(contained, start, stop)['indexed_prefix_read_bytes'] if contained else 0
    return {'complete_exact_requests': exact, 'contained_prefix_bytes': covered}


def model_owner_reads(rows, starts, names, width, last_ms):
    owner_reads, _ = named_owners(rows, starts, names, width, last_ms)
    result = {}
    for (name, start, stop), group in owner_reads.items():
        if not name.startswith('arc/pokemon') or not name.endswith('.trmdt.trpak'):
            continue
        whole = [(millis, ordinal) for lo, hi, millis, ordinal in group if (lo, hi) == (start, stop)]
        if whole:
            millis, ordinal = min(whole)
            result[name] = {'indexed_bytes': stop - start, 'first_ms': millis, 'first_ordinal': ordinal}
    return result


def resident(*, model_owners=False):
    """Keep startup reads for the single previously catalogued model descriptor."""
    foot, mounted, cuts, index_sha = controls()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == index_sha, 'academy_mount_source_romfs_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    if model_owners:
        walked = model_owner_reads(foot, starts, names, width, max(row[3] for row in foot))
        rode = model_owner_reads(mounted, starts, names, width, cuts[1])
        new = rode.keys() - walked.keys()
        moving = {name for name in new if rode[name]['first_ms'] > cuts[0]}
        require(source_stamp(IMAGE) == before, 'academy_mount_original_romfs_changed')
        print(json.dumps({'kind': 'violet_academy_complete_pokemon_model_owner_reads',
                          'on_foot_count': len(walked), 'through_mounted_idle_count': len(rode),
                          'shared_count': len(walked.keys() & rode.keys()), 'ride_only_count': len(new),
                          'ride_only_first_seen_after_on_foot_count': len(moving),
                          'ride_only_sample': [{'owner': name, **rode[name]} for name in
                                               sorted(new, key=lambda name: (name not in moving, rode[name]['first_ordinal']))[:12]],
                          'coarse_ride_cuts_ms': cuts, 'pack_payloads_opened': 0,
                          'active_actor_identity_verified': False}, allow_nan=False), flush=True)
        return
    require(names.count(RESIDENT_OWNER) == 1 and all(offset + size <= width for _, offset, size, _ in foot + mounted),
            'academy_mount_resident_exact_owner_or_trace_extent_changed')
    at = names.index(RESIDENT_OWNER)
    start, stop = starts[at:at + 2]
    stages = list(zip(cuts, ('through_reviewed_on_foot', 'on_foot_to_mounted_idle'), strict=True))
    mounted_proof = resident_reads(mounted, start, stop, stages)
    foot_proof = resident_reads(foot, start, stop, ((float('inf'), 'on_foot_control'),))
    key = fnv(RESIDENT_MEMBER)
    owners = archive_members(IMAGE, before[0], {key}, _Budget())[key]
    require(source_stamp(IMAGE) == before, 'academy_mount_original_romfs_changed')
    print(json.dumps({'kind': 'violet_academy_resident_model_candidate', 'catalogue_member_candidate': RESIDENT_MEMBER,
                      'indexed_owner': RESIDENT_OWNER, 'indexed_owner_bytes': stop - start,
                      'exact_canonical_owner': owners == [RESIDENT_OWNER], 'catalogue_owner_count': len(owners),
                      'controls': {'on_foot': foot_proof, 'ride': mounted_proof}, 'coarse_ride_cuts_ms': cuts,
                      'native_miraidon_identity_or_rider_binding_verified': False, 'pack_payloads_opened': 0},
                     allow_nan=False), flush=True)


def self_test():
    foot, mounted, cuts, _ = controls()
    assert len(foot) == 956 and len(mounted) == 1120 and cuts[0] < cuts[1]
    read = lambda at, size, time: (PACK_ARCHIVE.encode('ascii'), at, size, time)
    scene, ride, partial = 'arc/worldscene_sample.trmdl.trpak', 'arc/pokemon_exact_form.trmdl.trpak', 'arc/chara_expected.tranm.trpak'
    toy = [read(100, 100, 9), read(200, 80, 11), read(280, 20, 12), read(300, 90, 12), read(400, 100, 20)]
    starts, names = (100, 200, 300, 400, 500), (scene, ride, partial, ride)
    found = candidates([], toy, starts, names, 500, (10, 15))
    assert [row['owner'] for row in found] == [ride] and found[0]['indexed_prefix_read_bytes'] == 100
    assert not candidates([read(255, 1, 1)], toy, starts, names, 500, (10, 15))
    assert not candidates([], [read(200, 1, 9), *toy], starts, names, 500, (10, 15))
    moving_names = ('arc/fixture.tranm.trpak', 'arc/fixture.trskl.trpak', 'arc/fixture.tracp.trpak', 'arc/fixture.trmdl.trpak')
    moving_rows = [read(100, 100, 9), read(100, 100, 11), read(200, 80, 11),
                   read(280, 20, 12), read(300, 100, 12), read(400, 100, 15)]
    found = candidates([], moving_rows, starts, moving_names, 500, (10, 15), moving=True)
    assert [(row['owner'], row['exact_whole_read_ordinals']) for row in found] == [(moving_names[2], [5])]
    assert not candidates([read(350, 1, 1)], moving_rows, starts, moving_names, 500, (10, 15), moving=True)
    measured = resident_reads(toy, 200, 300, ((10, 'foot'), (15, 'mount')))
    assert measured == {'complete_exact_requests': [], 'contained_prefix_bytes': 100}
    measured = resident_reads([read(200, 100, 9), read(200, 100, 16)], 200, 300, ((10, 'foot'), (15, 'mount')))
    assert [row['phase'] for row in measured['complete_exact_requests']] == ['foot', 'after_reviewed_mounted_idle']
    model = 'arc/pokemon_fixture.trmdt.trpak'
    assert model_owner_reads([read(100, 100, 11)], [100, 200], [model], 200, 10) == {}
    assert model in model_owner_reads([read(100, 100, 11)], [100, 200], [model], 200, 11)
    print('Retained mount controls and synthetic whole, partial, already-resident and suffix checks passed.')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--self-test']:
        self_test()
    elif args in (['--resident'], ['--model-owners']):
        resident(model_owners=args == ['--model-owners'])
    elif args in ([], ['--moving']):
        main(moving=bool(args))
    else:
        raise SystemExit('Expected --moving, --resident, --model-owners or --self-test')
