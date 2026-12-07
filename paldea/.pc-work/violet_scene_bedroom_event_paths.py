"""Resolve the native bedroom's chair and two typed event subscenes."""

from hashlib import sha256
from io import BytesIO
import json
import posixpath
from time import monotonic

from story_avatar_player_template import template_witnesses
from violet_scene_bedroom_children_probe import event_witness
from violet_scene_academy_event_probe import inspect_event
from violet_scene_bedroom_owner_probe import (
    Archive, DATA, FRAME_SHA, IMAGE, MiB, OWNER, RUN, TRACE_LIMIT, WINDOW,
    _Budget, archive_members, bounded, fnv, member_coverage, read_member,
    source_stamp, trace_rows,
)


CHILDREN_SHA = '5d6f7a44bd109697504a30944fed10f5a6ab742032bfdc1adf6762a26a7f789c'
CHAIR = '../../../../../../obj_template/parts/event/event_a_t01_i01_obj_chair_01_/event_a_t01_i01_obj_chair_01.trsot'
SUBSCENES = ('../a_t01_i01_event/a_t01_i01_bg_event_/a_t01_i01_bg_event.trscn',
             '../a_t01_i01_event/a_t01_i01_npc_/a_t01_i01_npc.trscn')


def event_paths(event):
    rows = event['nested_direct_pointers']
    literals = {row['literal'] for row in rows if row['component'] == 'SubScene' and row['slot'] == 0}
    static = {row['literal'] for row in event['static_event_witnesses']['length_prefixed_witnesses']}
    if literals != set(SUBSCENES) or CHAIR not in static:
        raise ValueError('Expected the two typed subscenes and the exact chair template pointer.')
    directory = posixpath.dirname(event['logical_path'])
    options = {}
    for ref in (*SUBSCENES, CHAIR):
        base = posixpath.normpath(posixpath.join(directory, ref))
        valid_prefix = 'world/obj_template/parts/event/' if ref == CHAIR else 'world/scene/parts/field/room/a_t01_i01/'
        if not base.startswith(valid_prefix):
            raise ValueError('A resolved bedroom dependency escaped its witnessed role.')
        stem, suffix = posixpath.splitext(base)
        options[ref] = (base, stem + '_0' + suffix, stem + '_1' + suffix)
    return options


def main():
    raw, _ = bounded(DATA / 'violet-native-bedroom-children-witness-01.json', 128 * 1024)
    if sha256(raw).hexdigest() != CHILDREN_SHA:
        raise ValueError('Expected the accepted native bedroom children receipt.')
    report = json.loads(raw)
    event = report['children']['event']
    if report['owner'] != OWNER or report['native_frame_sha256'] != FRAME_SHA or not report['source_unchanged']:
        raise ValueError('The accepted native bedroom scope changed.')
    paths = event_paths(event)
    native = json.loads(bounded(RUN / 'receipt.json', 64 * 1024)[0])
    trace, _ = bounded(RUN / 'romfs-reads.log', TRACE_LIMIT)
    if sha256(trace).hexdigest() != native['archive_trace']['trace_sha256']:
        raise ValueError('The original bedroom read trace changed.')
    phase = [(i, offset, offset + size, millis) for i, (_, offset, size, millis)
             in enumerate(trace_rows(BytesIO(trace)), 1) if WINDOW[0] < millis <= WINDOW[1]]
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 14
    owners = archive_members(IMAGE, stamp[0], {fnv(path) for options in paths.values() for path in options}, budget)
    result = []
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        for literal, variants in paths.items():
            candidates = {path: owners[fnv(path)] for path in variants}
            row = {'literal': literal, 'catalogue_candidates': candidates}
            result.append(row)
            if any(len(value) > 1 for value in candidates.values()):
                continue
            available = [(path, value[0]) for path, value in candidates.items() if value]
            if not available or len({owner for _, owner in available}) != 1:
                continue
            path, owner = available[0]
            if not 0 < archive.packs[fnv(owner)][1] <= 4 * MiB:
                continue
            member, data, reason = read_member(archive, owner, fnv(path), MiB)
            if reason:
                continue
            details = (template_witnesses(data, budget) if literal == CHAIR
                       else inspect_event(data, budget, classify=event_witness))
            row.update(selected_path=path, member=member, typed_details=details,
                       native_complete_encoded_range=member_coverage(archive, owner, path, phase))
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The original Violet image changed during the probe.')
    with (DATA / 'violet-native-bedroom-event-dependencies-01.json').open('x', encoding='utf-8') as out:
        json.dump({'children_sha256': CHILDREN_SHA, 'dependencies': result, 'first_event_dispatch_verified': False}, out, indent=2)
        out.write('\n')
    print(json.dumps({'decoded_dependencies': sum('member' in row for row in result),
                      'native_complete_encoded_ranges': sum(bool(row.get('native_complete_encoded_range')) for row in result)}))


if __name__ == '__main__':
    main()
