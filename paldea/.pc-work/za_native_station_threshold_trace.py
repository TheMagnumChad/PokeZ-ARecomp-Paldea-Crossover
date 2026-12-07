"""Attribute the exact new archive ranges in the recorded native station prompt run."""

from bisect import bisect_right
from collections import Counter
import json
import re
import sys

from probe_world_resources import _Budget, fnv
from violet_scene_selector import archive_members
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_scene_delivery import QA
from za_native_station_asset_identity import pack_was_read
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, load_archive_index, trace_path, trace_rows


PROMPT = 'supplied-station-threshold-02'
HOLD = 'supplied-station-threshold-01'
LATEST_UNIQUE_MS = 56_970
EXPECTED_NEW_ARCHIVE_RANGES = 7
BYEBYE_PACK = 'arc/ik_messagedatEnglishscriptbyebye.tbl.trpak'
BYEBYE_PATHS = ('ik_message/dat/English/script/byebye.tbl',
                'ik_message/dat/English/scriptbyebye.tbl')
COMPANION_SUFFIXES = ('.blua.trpak', '.lua.trpak', '.luac.trpak', '.trscn.trpak', '.trsot.trpak', '.trins.trpak')
BYEBYE_STEM = re.compile(r'bye[_-]?bye(?![a-z])', re.I)


def companion_paths(pack):
    name = pack.removeprefix('arc/').removesuffix('.trpak')
    for prefix in ('script/lua/bin/release', 'world/ik_scene/field/area', 'world/ik_scene/parts'):
        flattened = prefix.replace('/', '')
        if not name.startswith(flattened):
            continue
        tail = name[len(flattened):]
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,90}\.[A-Za-z0-9]{1,10}', tail):
            return ()
        return [f'{prefix}/{tail}', *(f'{prefix}/{tail[:k]}/{tail[k:]}' for k in range(1, tail.index('.'))
                                      if BYEBYE_STEM.search(tail[k:]))]
    return ()


def nearby_catalogue(starts, names, prompt, held, anchor):
    centre = names.index(BYEBYE_PACK)
    if (starts[centre] != anchor['offset'] or anchor['bytes_requested'] > starts[centre + 1] - starts[centre]):
        raise ValueError('Expected the exact historically observed English bye-bye read interval')
    alternatives = [i for i, name in enumerate(names) if name and BYEBYE_STEM.search(name)]
    companions = [i for i in alternatives if names[i].lower().endswith(COMPANION_SUFFIXES)]
    if len(companions) > 16:
        raise ValueError('Expected a bounded set of exact byebye script or scene names')

    def info(i):
        start, end = starts[i:i + 2]
        entry_reads = [row for row in prompt if row[1] < end and row[2] > start]
        return {'pack': names[i], 'entry_read_count': len(entry_reads),
                'late_entry_read_count': sum(abs(row[3] - LATEST_UNIQUE_MS) <= 1200 for row in entry_reads),
                'no_prompt_read_overlap': pack_was_read((start, end - start), held)}

    adjacent = range(max(0, centre - 3), min(len(names), centre + 4))
    return {'same_stem_catalogue_count': len(alternatives), 'same_stem_script_or_scene_packs': [info(i) for i in companions],
            'physical_neighbors': [info(i) for i in adjacent if names[i] and i != centre]}


def read_history(run):
    data = receipt(QA / run / 'receipt.json')
    if (data['exit_code'] != 0 or not data['game_render_series_complete'] or not data['seeded_qa_save']
            or not data['known_host_and_game_library'] or not data['source_romfs_unchanged']):
        raise ValueError('Expected both verified historical native render runs')
    with trace_path(QA / run / 'romfs-reads.log').open('rb') as stream:
        return list(trace_rows(stream))


def difference(prompt, hold):
    held = {row[:3] for row in hold}
    new = {(path, start, width): (ordinal, millis)
           for ordinal, (path, start, width, millis) in reversed(list(enumerate(prompt, 1)))
           if (path, start, width) not in held and width}
    packed = [(ordinal, start, start + width, millis) for (path, start, width), (ordinal, millis) in new.items()
              if path == PACK_ARCHIVE.encode()]
    packed.sort(key=lambda row: row[0])
    other = Counter(path.decode('utf-8') for path, _, _ in new if path != PACK_ARCHIVE.encode())
    return packed, other


def attribute(starts, names, packed, held):
    results = []
    for ordinal, start, stop, millis in packed:
        first = max(0, bisect_right(starts, start) - 1)
        last = min(len(names), bisect_right(starts, stop - 1))
        packs = []
        for i in range(first, min(last, first + 8)):
            if not names[i]:
                continue
            width = min(starts[i + 1], stop) - max(starts[i], start)
            if width <= 0:
                continue
            packs.append({'pack': names[i], 'overlap_bytes': width, 'read_begins_at_pack_start': start == starts[i],
                          'read_fully_within_pack': start >= starts[i] and stop <= starts[i + 1],
                          'pack_interval_also_read_in_no_prompt': pack_was_read((starts[i], starts[i + 1] - starts[i]), held)})
        results.append({'ordinal': ordinal, 'first_read_ms': millis, 'offset': start, 'bytes_requested': stop - start,
                        'named_overlaps': packs, 'interval_attribution_truncated': last - first > 8})
    return results


def main():
    if sys.argv[1:] not in ([], ['--byebye-catalogue']):
        raise ValueError('Expected no arguments or --byebye-catalogue')
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected current staged offline inputs')
    prompt, hold = read_history(PROMPT), read_history(HOLD)
    packed, other = difference(prompt, hold)
    if len(packed) != EXPECTED_NEW_ARCHIVE_RANGES or packed[-1][3] != LATEST_UNIQUE_MS:
        raise ValueError('Historical threshold differential no longer matches the reported seven ranges')
    image = INPUT / 'za/romfs.bin'
    if image.resolve(strict=True) != image:
        raise ValueError('Expected the direct private archive metadata source')
    stamp = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    if any(stop > size for _, _, stop, _ in packed):
        raise ValueError('Historical differential exceeded the exact archive size')
    held = [(ordinal, at, at + width, millis) for ordinal, (path, at, width, millis) in enumerate(hold, 1)
            if path == PACK_ARCHIVE.encode() and width and at + width <= size]
    rows = attribute(starts, names, packed, held)
    if sys.argv[1:]:
        prior = receipt(PRIVATE / 'runs/paldea-unified-za-supplied-station-threshold-trace-01/child.log')
        anchor = rows[-1]
        matches = anchor['named_overlaps']
        if (anchor != prior['latest_new_archive_range'] or len(matches) != 1
                or matches[0]['pack'] != BYEBYE_PACK or not matches[0]['read_begins_at_pack_start']
                or not matches[0]['read_fully_within_pack'] or matches[0]['pack_interval_also_read_in_no_prompt']):
            raise ValueError('Expected the exact English byebye prompt-only message owner witness')
        prompt_archive = [(ordinal, start, start + width, millis)
                          for ordinal, (path, start, width, millis) in enumerate(prompt, 1)
                          if path == PACK_ARCHIVE.encode() and width and start + width <= size]
        nearby = nearby_catalogue(starts, names, prompt_archive, held, anchor)
        candidates = {BYEBYE_PACK: BYEBYE_PATHS, **{row['pack']: companion_paths(row['pack'])
                                                    for row in nearby['same_stem_script_or_scene_packs']}}
        keys = {fnv(path) for paths in candidates.values() for path in paths}
        owners = archive_members(image, stamp[0], keys, _Budget())
        exact = {pack: [path for path in paths if owners[fnv(path)] == [pack]] for pack, paths in candidates.items()}
        if source_stamp(image) != stamp or any(len(paths) > 1 for paths in exact.values()):
            raise ValueError('Byebye logical path is ambiguous or the staged metadata changed')
        for row in nearby['same_stem_script_or_scene_packs']:
            row['unique_canonical_path'] = next(iter(exact[row['pack']]), None)
        print(json.dumps({'message_pack': BYEBYE_PACK, 'message_path_unique_owner_verified': next(iter(exact[BYEBYE_PACK]), None),
                          'prompt_archive_read_ordinal': anchor['ordinal'],
                          **nearby,
                          'pack_payloads_read': 0, 'dialogue_or_departure_callback_verified': False},
                         indent=2), flush=True)
        return
    print(json.dumps({'prompt_run': PROMPT, 'no_prompt_run': HOLD, 'prompt_recorded_only_no_choice_confirmed': True,
                      'different_input_timing_and_duration': True, 'new_archive_ranges': rows,
                      'latest_new_archive_range': rows[-1], 'new_nonarchive_range_counts': dict(other),
                      'pack_payloads_read': 0, 'event_owner_native_call_or_acceptance_verified': False},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
