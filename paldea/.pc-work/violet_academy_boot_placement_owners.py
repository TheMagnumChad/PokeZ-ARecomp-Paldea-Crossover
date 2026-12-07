"""Compare the retained stock courtyard and lobby fresh-Continue archive metadata."""

from hashlib import sha256
import json
import os
import re
import sys

from violet_academy_courtyard_resources import OWNER as OUTDOOR_COLLIDER, SPAN as OUTDOOR_SPAN
from violet_academy_lobby_entry_owners import EXACT_LOBBY, OWNER as LOBBY_OWNER
from violet_academy_miraidon_owners import ACADEMY_COURTYARD, FOOT, FOOT_FRAME_SHA, FOOT_SHA, replay
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import extent, frame_stamp, named_owners
from violet_scene_enrollment_attribution import IMAGE, PACK_ARCHIVE, PROBE, STOCK_BUILD_ID, bounded, capture_name, json_input, require
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


LOBBY = 'resume-academy-lobby-01'
LOBBY_SHA = '4e3d446a863d5af3f67161c668465fe62822cf2ae48daf2c8b01be161394b912'
LOBBY_FRAME_SHA = '2ed2ac8f33f8d7336941d463b27ef86b59dcdd3b97ab4fd46786513f30d29b62'
FRAME = 3780
PLACEMENT_NAME = re.compile(r'arc/[a-z0-9_/.-]{1,230}\.(trins|trscn|trwld)\.trpak')
REPORT_LIMIT = 32


def sealed_boot(label, receipt_sha, frame_sha, kind, count, checkpoint, probe):
    path, receipt, rows, stamp = replay(label, receipt_sha, kind, count, [(2100, 'A')], probe, checkpoint=checkpoint)
    name = capture_name(FRAME)
    png = frame_stamp(path, receipt, (name, frame_sha))
    started = getattr(stamp, 'st_birthtime_ns', stamp.st_ctime_ns if os.name == 'nt' else 0)
    cutoff = (png - started) // 1_000_000
    require(started and receipt['scheduled_inputs'] == ['2100 A 10'] and list(receipt['frame_sha256'])[-1] == name
            and 0 < max(row[3] for row in rows) <= cutoff <= 180_000, 'academy_boot_exact_prefix_endpoint_changed')
    return receipt, rows, cutoff


def outside_only_complete(outdoor, indoor_ranges):
    found = []
    for (name, start, stop), reads in outdoor.items():
        match = PLACEMENT_NAME.fullmatch(name)
        if not match or overlap_count(indoor_ranges, start, stop):
            continue
        cover = extent(reads, start, stop)
        if cover['indexed_prefix_read_bytes'] == stop - start:
            found.append({'owner': name, 'suffix': match[1], 'archive_interval_start': start, **cover})
    return sorted(found, key=lambda row: row['first_read_ordinal'])


def require_positive(owner, pos, opposite, start, size):
    marker = extent(pos[(owner, start, start + size)], start, start + size)
    require(marker['indexed_prefix_read_bytes'] == size and not overlap_count(opposite, start, start + size),
            'academy_boot_exact_directional_positive_control_changed')
    return marker


def main():
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'academy_boot_stock_probe_identity_changed')
    exterior, outer, outside_cut = sealed_boot(FOOT, FOOT_SHA, FOOT_FRAME_SHA,
        'violet_native_reference_resume_academy_courtyard', 956, ACADEMY_COURTYARD, probe)
    interior, inner, inside_cut = sealed_boot(LOBBY, LOBBY_SHA, LOBBY_FRAME_SHA,
        'violet_native_reference_resume_academy_lobby', 630, 'bedroom-route-academy-lobby-save-01', probe)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(exterior['bound_sha256'] == interior['bound_sha256']
            and sha256(index).hexdigest() == exterior['bound_sha256']['source_romfs_index'], 'academy_boot_common_index_identity_changed')
    stamp = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    outer_owners, _ = named_owners(outer, starts, names, width)
    inner_owners, _ = named_owners(inner, starts, names, width)
    exterior_reads, interior_reads = ([(i, at, size, ms) for i, (_, at, size, ms) in enumerate(rows, 1)] for rows in (outer, inner))
    positives = {'stock_lobby': require_positive(LOBBY_OWNER, inner_owners, exterior_reads, EXACT_LOBBY[1], EXACT_LOBBY[2]),
                 'stock_courtyard_collider': require_positive(OUTDOOR_COLLIDER, outer_owners, interior_reads, *OUTDOOR_SPAN)}
    owners = outside_only_complete(outer_owners, interior_reads)
    require(source_stamp(IMAGE) == stamp, 'academy_boot_original_romfs_changed')
    print(json.dumps({'kind': 'violet_academy_original_courtyard_vs_lobby_boot_owner_join',
                      'frame': FRAME, 'checkpoint_receipt_sha256': {'outdoor': FOOT_SHA, 'indoor': LOBBY_SHA},
                      'reviewed_frame_sha256': {'outdoor': FOOT_FRAME_SHA, 'indoor': LOBBY_FRAME_SHA},
                      'archive_reads': {'outdoor': len(outer), 'indoor': len(inner)}, 'coarse_frame_upper_ms': {'outdoor': outside_cut, 'indoor': inside_cut},
                      'entire_retained_trace_used': True, 'positive_controls': positives,
                      'outdoor_only_complete_named_owner_count': len(owners), 'owner_samples': owners[:REPORT_LIMIT],
                      'owner_samples_truncated': len(owners) > REPORT_LIMIT, 'pack_payloads_opened': 0,
                      'typed_model_reference_verified': False, 'world_placement_verified': False}, allow_nan=False), flush=True)


def self_test():
    selected = 'arc/worldfieldoutdoor.trins.trpak'
    preload = 'arc/worldfieldshared.trscn.trpak'
    partial = 'arc/worldfieldincomplete.trwld.trpak'
    outside = {(selected, 100, 130): [(100, 130, 6, 1)], (preload, 200, 220): [(200, 220, 8, 2)],
               (partial, 400, 440): [(400, 410, 10, 3)], ('arc/notplacement.trmdl.trpak', 600, 700): [(600, 700, 11, 4)]}
    assert [row['owner'] for row in outside_only_complete(outside, [(1, 195, 10, 4)])] == [selected]


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            self_test()
        else:
            require(not sys.argv[1:], 'academy_boot_no_arguments_expected')
            main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'academy_boot_placement_join_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
