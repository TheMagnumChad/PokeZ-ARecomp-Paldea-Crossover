"""Prepare a stock alternate-floor control through the verified native scene-key shape."""

import json
import posixpath
from time import monotonic

from build_za_hotel_host_clock import digest, require
from story_avatar_uniform_trace import pinned
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_hotel_2f_carrier_catalogue import candidate_keys
from za_hotel_2f_destination_live import NAME_RUN, exact_name
from za_hotel_lobby_root_resource import NATIVE_SHA
from za_hotel_root_key_handoff import RUN, readback
from za_native_hotel_elevator_2f_scene import AREA, admission
from za_native_hotel_elevator_floor_trace import PINS_PATH, SECOND, checked_outcome_pins
from za_native_scene_delivery import HOTEL_PACK, QA
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT


KEY_RECEIPT_SHA = 'c447aae424c856f822c77b81860e4d937b10c89cc64977463d11a68a484f7c39'
MOUNT = 'data:/'


def exact_trace(root):
    return bounded_bytes(root / 'romfs-reads.log', 4 << 20).decode('ascii').splitlines()


def alternate_name(original, area):
    folder, leaf = posixpath.split(original)
    prefix, directory = posixpath.split(folder)
    require(directory == 't1_i001_' and leaf == 't1_i001.trscn', 'Expected only the proven stock Hotel root form')
    return posixpath.join(prefix, area + '_', area + '.trscn')


def scene_key(name):
    return {'fragment_lengths': [len(MOUNT), len(name)], 'combined_bytes': len(MOUNT) + len(name),
            'native_key': f'{fnv(MOUNT + name):016x}'}


def main():
    prior = pinned(QA / NAME_RUN / 'receipt.json', NATIVE_SHA)['hotel_2f_storage_request']
    handoff = pinned(QA / RUN / 'receipt.json', KEY_RECEIPT_SHA)['hotel_2f_storage_request']['native_scene_key_handoff']
    name_log = bounded_bytes(QA / NAME_RUN / 'game.log', 16 << 20).decode('utf-8', errors='replace').lower()
    original = exact_name(name_log, prior['destination_carrier']['thread'])
    parsed = readback(bounded_bytes(QA / RUN / 'game.log', 16 << 20).decode('utf-8', errors='replace').lower(), exact_trace(QA / RUN))
    native = scene_key(original)
    require(handoff == parsed['native_scene_key_handoff'] and handoff['prefix_is_data_mount'] is True
            and native['fragment_lengths'] == [handoff['prefix_bytes'], handoff['root_path_bytes']]
            and native['native_key'] == handoff['key_for_exact_unnumbered_path'], 'Authored two-fragment descriptor disagrees with native output')
    alternate = alternate_name(original, AREA)
    proposed = scene_key(alternate)
    require(proposed['native_key'] != native['native_key'], 'The two root paths collide in the native key function')

    admission()
    _, receipt_sha, trace_sha, rows, _ = checked_outcome_pins(bounded_bytes(PINS_PATH, 8192))[SECOND]
    pinned(QA / SECOND / 'receipt.json', receipt_sha)
    require(digest(QA / SECOND / 'romfs-reads.log') == trace_sha, 'The native 2F archive trace changed')
    alternate_trace = exact_trace(QA / SECOND)
    require(len(alternate_trace) == rows, 'The stock 2F trace length changed')

    numbered = [candidate_keys(name)['numbered_root_member'] for name in (original, alternate)]
    keys = list(map(fnv, numbered))
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 10
    catalogue = archive_members(image, stamp[0], set(keys), budget)
    require(catalogue[keys[0]] == [HOTEL_PACK], 'The stock first-floor root owner changed')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for candidate, key, trace in zip((native, proposed), keys, (exact_trace(QA / RUN), alternate_trace), strict=True):
            owners = catalogue[key]
            intervals = [archive.packs[fnv(owner)] for owner in owners]
            prefixes = tuple(f'arc/data.trpfs {at:x} {size:x} ' for at, size in intervals)
            candidate.update(numbered_catalogue_rows=len(owners), exact_owner_reads=[ordinal for ordinal, row in enumerate(trace, 1)
                                                                                      if row.startswith(prefixes)])
        require(archive.total_read == 0, 'The exact control preflight opened archive payloads')
    require(source_stamp(image) == stamp and native['exact_owner_reads'] == [1044], 'Expected the sealed stock lobby delivery')
    print(json.dumps({'native_handoff_receipt_sha256': KEY_RECEIPT_SHA, 'stock_lobby': native, 'stock_second_floor': proposed,
                      'independent_stock_alternate_available': proposed['numbered_catalogue_rows'] == 1 and bool(proposed['exact_owner_reads']),
                      'native_transition_overridden': False, 'archive_payloads_opened': 0}), flush=True)


if __name__ == '__main__':
    main()
