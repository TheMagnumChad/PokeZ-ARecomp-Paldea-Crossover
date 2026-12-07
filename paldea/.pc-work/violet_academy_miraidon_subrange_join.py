"""Check proper pack subranges in the sealed matched Violet ride and walk recordings."""

from hashlib import sha256
import json
import os
import re
import sys

from story_avatar_catalog import RIDE_ACTOR_PREFIXES, RIDE_ACTOR_TYPES, RIDE_CONTEXT, RIDE_NAME, RIDE_PROP_CONTEXT
from violet_academy_miraidon_owners import (
    ACADEMY_COURTYARD, CONTROLS, FOOT, FOOT_FRAME_SHA, FOOT_SHA, MOUNT, MOUNT_FRAMES, MOUNT_SHA, OWNER, replay,
)
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import frame_stamp, named_owners
from violet_scene_enrollment_attribution import IMAGE, PACK_ARCHIVE, PROBE, STOCK_BUILD_ID, bounded, capture_name, json_input, require, select_cuts
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


WALK = 'bedroom-route-academy-miraidon-foot-motion-01'
WALK_SHA = 'a8dd3551cded0ec4fa4df66c4fa25a8f2f0666013de9254408dd27a81d50c456'
WALK_TRACE_SHA = '1be33c55a08f8af3a6c2eeff7e7ee7ac21b5ad5e732d554690ec8c637ddc0379'
WALK_FRAMES = {
    3780: '1c4a426ff06a3c019f2c96717fd342ad777faeb310add8692aabe25ea2f1d308',
    4080: '28c436801bb76e8bd75471c187874d04b8b656a0c2bbfcc4b923c16e9c19e139',
    4680: 'fe302d8d722b49d6c70da13e91b44d2d21553e95bcbef99158296018e7bb356f',
}
FRAMES = (3780, 4080, 4680)
REPORT_LIMIT = 8


def cuts(path, receipt, stat, digests):
    stamps = {frame: frame_stamp(path, receipt, (capture_name(frame), digests[frame])) for frame in FRAMES}
    birth = getattr(stat, 'st_birthtime_ns', stat.st_ctime_ns if os.name == 'nt' else None)
    return select_cuts(list(FRAMES), stamps, birth, None, FRAMES[0])


def witnesses(mounted, walked, starts, names, archive_width, mount_cuts):
    first, idle, moving = mount_cuts
    owners, _ = named_owners(mounted, starts, names, archive_width, moving)
    # Ignore the whole covered address interval even when a control requested it in different chunks.
    require(all(0 <= offset < offset + width <= archive_width for _, offset, width, _ in walked),
            'miraidon_matched_walk_trace_extent_invalid')
    prior = [row for row in mounted if row[3] <= first]
    excluded = prior + walked
    result = []
    for (owner, start, stop), reads in owners.items():
        name = owner.casefold()
        match = OWNER.fullmatch(name)
        if (match is None or match['suffix'] not in RIDE_ACTOR_TYPES or RIDE_PROP_CONTEXT.search(name)
                or not (name.startswith(RIDE_ACTOR_PREFIXES) or RIDE_CONTEXT.search(name) or RIDE_NAME.search(name))):
            continue
        pending = {}
        for lo, hi, ms, ordinal in reads:
            if ms <= first or (lo, hi) == (start, stop) or overlap_count(excluded, lo, hi):
                continue
            evidence = pending.setdefault((lo, hi), {
                'owner': owner, 'owner_archive_start': start, 'owner_bytes': stop - start,
                'subrange_offset_in_owner': lo - start, 'subrange_bytes': hi - lo,
                'first_read_ordinal': ordinal, 'earlier_or_walk_owner_overlap': bool(overlap_count(excluded, start, stop)),
                'mount_to_idle_reads': 0, 'idle_to_movement_reads': 0,
            })
            evidence['mount_to_idle_reads' if ms <= idle else 'idle_to_movement_reads'] += 1
        result.extend(pending.values())
    return sorted(result, key=lambda row: row['first_read_ordinal'])


def main():
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'miraidon_matched_probe_changed')
    kind = 'violet_native_reference_bedroom_route'
    mount_path, mount, mounted, mount_stat = replay(MOUNT, MOUNT_SHA, kind, 1120, CONTROLS, probe)
    walk_path, walk, walked, walk_stat = replay(WALK, WALK_SHA, kind, 1083, CONTROLS[::2], probe)
    baseline = mount['baseline']
    require(baseline == walk['baseline'] and (baseline['run'], baseline['receipt_sha256'], baseline['frame'],
            baseline['frame_sha256'], baseline['checkpoint']) == (FOOT, FOOT_SHA, 3780, FOOT_FRAME_SHA, ACADEMY_COURTYARD)
            and mount['bound_sha256'] == walk['bound_sha256'] and walk['archive_trace']['trace_sha256'] == WALK_TRACE_SHA
            and walk['scheduled_inputs'] == ['2100 A 10', '4550 LSTICK 0 28000 100']
            and mount['scheduled_inputs'] == ['2100 A 10', '3900 PLUS 10', '4550 LSTICK 0 28000 100', '5050 PLUS 10'],
            'miraidon_matched_court_checkpoint_or_inputs_changed')
    mount_cuts = cuts(mount_path, mount, mount_stat, MOUNT_FRAMES)
    walk_cuts = cuts(walk_path, walk, walk_stat, WALK_FRAMES)
    require(mount_cuts[1:] == [72735, 82841]
            and sum(mount_cuts[1] < ms <= mount_cuts[2] for _, _, _, ms in mounted) == 38,
            'miraidon_original_reviewed_movement_interval_changed')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == mount['bound_sha256']['source_romfs_index'], 'miraidon_matched_source_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    result = witnesses(mounted, walked, starts, names, width, mount_cuts)
    require(source_stamp(IMAGE) == before, 'miraidon_matched_source_image_changed')
    print(json.dumps({
        'kind': 'violet_academy_miraidon_matched_proper_subranges',
        'walk_receipt_sha256': WALK_SHA, 'mount_receipt_sha256': MOUNT_SHA, 'walk_trace_sha256': WALK_TRACE_SHA,
        'reviewed_frames': FRAMES, 'coarse_png_write_window_ms': {'walk': walk_cuts, 'mounted': mount_cuts},
        'candidate_count': len(result), 'identities_withheld_due_to_bound': len(result) > REPORT_LIMIT,
        'candidate_ranges': result if len(result) <= REPORT_LIMIT else [],
        'pack_payloads_opened': 0, 'actor_or_rider_binding_verified': False,
    }, allow_nan=False), flush=True)


def self_test():
    def read(lo, width, ms):
        return PACK_ARCHIVE.encode(), lo, width, ms

    names = ('arc/charamotion_ride.tranm.trpak', 'arc/pokemonmodel.trskl.trpak', 'arc/pokemonmotion.tracp.trpak',
             'arc/fieldprop.trmsh.trpak')
    mounted = [read(100, 12, 9), read(110, 10, 11), read(145, 8, 11), read(145, 8, 16), read(180, 15, 16),
               read(200, 100, 16), read(303, 5, 17), read(490, 10, 17), read(360, 4, 21)]
    # Different chunks cover 180..195. A cross-owner request overlaps the candidate starting at 303.
    walked = [read(175, 10, 1), read(185, 15, 20), read(299, 8, 25)]
    rows = witnesses(mounted, walked, (100, 200, 300, 400, 500), names, 500, (10, 15, 20))
    assert len(rows) == 1 and (rows[0]['owner'], rows[0]['subrange_offset_in_owner'], rows[0]['first_read_ordinal'],
                              rows[0]['earlier_or_walk_owner_overlap'], rows[0]['mount_to_idle_reads'],
                              rows[0]['idle_to_movement_reads']) == (names[0], 45, 3, True, 1, 1)
    assert not witnesses(mounted, [*walked, read(144, 10, 25)], (100, 200, 300, 400, 500), names, 500, (10, 15, 20))
    print('Synthetic proper subrange, overlapping controls, full-owner exclusion and phase tests passed.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif not sys.argv[1:]:
        try:
            main()
        except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
            reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
            print(json.dumps({'miraidon_matched_subrange_join_failed': type(error).__name__, 'reason': reason}), flush=True)
            raise SystemExit(1) from None
    else:
        raise SystemExit('Expected no argument or --self-test.')
