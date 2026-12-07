"""Inspect bounded hierarchy and transform witnesses in the two exact p0 skeletons."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isfinite
import struct
from time import monotonic

from story_avatar_binding_probe import SV_SKELS, ZA_SKEL, child_rows, direct_name, read_descriptor
from story_avatar_first_lod_remap import EXPECTED
from story_avatar_first_lod_stage import PROOFS
from story_avatar_shared_trace import RUNS
from story_avatar_skin_probe import ordered_skeleton
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_station_asset_identity import archive_reads
from za_native_trace_packs import INPUT


SKELETONS = {
    'za': (ZA_SKEL, 'arc/ik_charamodel_pc_basemodelp0_base.trmdl.trpak', 27940,
           '3b404bfdda3cf16cdd364f73ed95fab8c5c56d10c64e8346a2dbbdaea5987df7'),
    'violet': (SV_SKELS[0], 'arc/charamodel_pc_basemodelp0_base.trmdl.trpak', 15092,
               'b95e5197ab9b95a51e54cf0b3526df3385fd77c7804f45ddd9e4deae5f14280c'),
}
CHAINS = [tuple(f'{side}_{part}' for part in ('leg_01', 'leg_02', 'foot', 'toe')) for side in ('left', 'right')]
FOCUS = ('chara_root', 'origin', 'waist', 'hips', *(name for chain in CHAINS for name in chain))


def inline_spans(table):
    offsets = sorted((offset, slot) for slot, offset in enumerate(table.slots) if offset)
    return {slot: (table.at + start, stop - start) for (start, slot), (stop, _) in
            zip(offsets, (*offsets[1:], (table.byte_size, -1)))}


def ancestor_set(parent, joint, root):
    visited = set()
    while (joint := parent[joint]) is not None:
        if joint in visited:
            return None
        visited.add(joint)
    return visited if root in visited else None


def named_hierarchy(parent, names):
    if len(parent) != len(names) or parent[0] is not None or any(
            index is None or not 0 <= index < len(names) for index in parent[1:]):
        return None
    links = [set(), *(ancestor_set(parent, joint, 0) for joint in range(1, len(names)))]
    if any(value is None for value in links):
        return None
    ordinals = {name: i for i, name in enumerate(names)}
    limbs = [(ancestor, child) for chain in CHAINS for ancestor, child in zip(chain, chain[1:])]
    if any(ordinals[ancestor] not in links[ordinals[child]] for ancestor, child in limbs):
        return None
    return {name: names[parent[ordinals[name]]] if parent[ordinals[name]] is not None else None for name in FOCUS}


def parent_candidates(rows, names):
    fields = [inline_spans(row) for row in rows]
    candidates = {}
    for slot in sorted(set().union(*fields) - {0}):
        for width, code in ((2, 'h'), (4, 'i')):
            present = [spans[slot] for spans in fields if slot in spans]
            if len(present) < len(rows) - 4 or any(span != width for _, span in present):
                continue
            present_values = [row.reader.unpack(code, spans[slot][0]) if slot in spans else None
                              for row, spans in zip(rows, fields)]
            for default in (0, -1) if None in present_values else (None,):
                raws = [default if value is None else value for value in present_values]
                for delta, sentinel in ((0, -1), (1, -1), (1, -2)):
                    parent = tuple(None if value == sentinel else value + delta for value in raws)
                    named = named_hierarchy(parent, names)
                    if named is not None:
                        row = candidates.setdefault(parent, {'focus_direct_parent_names': named, 'encodings': []})
                        row['encodings'].append({'field_slot': slot, 'signed_scalar_bytes': width, 'ordinal_delta': delta,
                                                 'root_sentinel': sentinel, 'absent_assumed_default': default})
    return list(candidates.values())


def float_blocks(table, *, nested=True):
    for slot, (at, extent) in inline_spans(table).items():
        if slot == 0 and nested:
            continue
        if 12 <= extent <= 64 and not extent % 4 and not at % 4:
            values = struct.unpack_from(f'<{extent // 4}f', table.reader.data, at)
            if all(isfinite(value) and abs(value) <= 100000 and (not value or abs(value) >= 1e-30) for value in values):
                yield f'field/{slot}', values
        if not nested or extent != 4:
            continue
        try:
            target = table.pointer(slot, required=True)
            if target >= table.at + table.byte_size:
                for branch, values in float_blocks(table.reader.table(target), nested=False):
                    yield f'table/{slot}/{branch}', values
        except ValueError:
            table.reader.budget.check()


def transform_candidates(rows, names):
    grouped = defaultdict(dict)
    for name, row in zip(names, rows):
        if name in FOCUS:
            for route, values in float_blocks(row):
                grouped[(route, len(values))][name] = values
    results = {}
    for (route, width), fields in sorted(grouped.items()):
        if len(fields) < 6:
            continue
        ordered = list(fields.values())
        unit_quat_groups = [i for i in range(0, width - 3) if all(
            abs(sum(v * v for v in row[i:i + 4]) - 1) <= .003 for row in ordered)]
        mirror_groups = [i for i in range(0, width - 2) if sum(
            abs(fields[left][i] + fields[right][i]) <= .003 and abs(fields[left][i]) > .003
            and all(abs(fields[left][i + j] - fields[right][i + j]) <= .003 for j in (1, 2))
            for left, right in zip(*CHAINS) if left in fields and right in fields) >= 2]
        results[f'{route}/{width}f'] = {'focus_values': fields, 'near_unit_quaternion_windows': unit_quat_groups,
                                      'mirrored_first_component_windows': mirror_groups,
                                      'identity_triplet_windows': [i for i in range(0, width - 2) if all(
                                          all(abs(v - 1) <= .003 for v in row[i:i + 3]) for row in ordered)]}
    return results


def inspect(payload, names, budget):
    root = _Reader(memoryview(payload), budget).root
    rows = child_rows(root, 1)
    if [direct_name(row, 0) for row in rows] != names:
        raise ValueError('Exact p0 joint record order differs from the verified binding proof')
    focus_envelopes = {}
    for name, row in zip(names, rows):
        if name not in FOCUS:
            continue
        spans = inline_spans(row)
        scalars = {}
        for slot, (at, extent) in spans.items():
            if slot and extent in (2, 4):
                value = row.reader.unpack('h' if extent == 2 else 'i', at)
                if -2 <= value < len(names):
                    scalars[str(slot)] = value
        focus_envelopes[name] = {'inline_bytes': row.byte_size, 'field_spans': {
            str(slot): extent for slot, (_, extent) in spans.items()}, 'in_range_untyped_scalar_words': scalars}
    return {'named_rows': len(rows), 'other_root_table_counts': {str(slot): len(child_rows(root, slot))
             for slot in (2, 3)}, 'focus_record_envelopes': focus_envelopes,
            'parent_field_candidates': parent_candidates(rows, names),
            'finite_transform_shaped_fields': transform_candidates(rows, names)}


def audit(image, title, baseline, budget, *, describe=inspect):
    path, pack, size, digest = SKELETONS[title]
    entry = baseline['archive_member']
    if (baseline['logical_path'], entry['pack'], entry['member_hash'], entry['decoded_size_declared'],
        entry['decoded_sha256']) != (path, pack, f'{fnv(path):016x}', size, digest):
        raise ValueError('Prior exact p0 skeleton provenance changed')
    count, order_sha = EXPECTED[title]['skeleton_order']
    names = ordered_skeleton(baseline, count)
    if names[0] != 'chara_root' or sha256('\0'.join(names).encode('ascii')).hexdigest() != order_sha:
        raise ValueError('Exact p0 skeleton order changed')
    stamp = source_stamp(image)
    owners = archive_members(image, stamp[0], {fnv(path)}, budget)
    if owners != {fnv(path): [pack]}:
        raise ValueError('Exact p0 skeleton directory ownership changed')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        traces = {run: archive_reads(run, archive.end - archive.start) for run in RUNS} if title == 'za' else {}
        meta, payload = read_descriptor(archive, path, pack, traces)
        if meta != {key: baseline[key] for key in meta} or sha256(payload).hexdigest() != digest:
            raise ValueError('Exact p0 skeleton readback changed')
        if title == 'za' and not all(meta['native_encoded_member_coverage'].get(run) for run in RUNS):
            raise ValueError('Expected full native p0 skeleton member coverage')
        report = describe(payload, names, budget)
        if set(archive.opened) != {pack}:
            raise ValueError('Another skeleton archive pack was opened')
    if source_stamp(image) != stamp:
        raise ValueError('Skeleton source changed during inspection')
    return meta | report


def compare(za, violet):
    a, b = (row['finite_transform_shaped_fields'] for row in (za, violet))
    changes = {}
    for field in sorted(a.keys() & b.keys()):
        x, y = (snapshot[field]['focus_values'] for snapshot in (a, b))
        common = sorted(x.keys() & y.keys())
        if common:
            changes[field] = {'shared_joint_records': len(common), 'word_value_differences_by_name': {
                n: round(max(abs(u - v) for u, v in zip(x[n], y[n])), 8) for n in common}}
    return changes


def main():
    ArgumentParser(description=__doc__).parse_args()
    inputs = receipt(INPUT / 'input-receipt.json')
    binding = receipt(INPUT / PROOFS[1])
    if not all(inputs.get(k) is True for k in ('both_inputs_ready', 'source_files_unchanged', 'offline')) or not (
            binding['source_unchanged'] is True):
        raise ValueError('Expected current offline inputs and archived skeleton witness')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    titles = {title: audit(INPUT / path, title, binding['titles'][title]['skeleton'], budget)
              for title, path in (('za', 'za/romfs.bin'), ('violet', 'violet/extracted/v400/romfs/romfs.bin'))}
    comparison = compare(titles['za'], titles['violet'])
    report = {'titles': titles, 'same_route_float_field_comparison': comparison, 'skeleton_descriptors_decoded': 2,
              'typed_parent_transform_or_bind_pose_verified': False, 'source_unchanged': True}
    with (INPUT / 'story-avatar-rest-proof-01.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'parent_candidates': {title: len(row['parent_field_candidates']) for title, row in titles.items()},
                      'same_route_transform_shaped_fields': len(comparison)}), flush=True)


if __name__ == '__main__':
    main()
