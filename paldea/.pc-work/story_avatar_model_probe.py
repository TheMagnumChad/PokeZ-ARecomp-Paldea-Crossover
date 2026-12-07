"""Resolve three exact avatar descriptors and their one-hop archive references."""

from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import PurePosixPath
import re
from time import monotonic

from story_avatar_player_template import checked_tokens
from story_avatar_shared_trace import RUNS
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv, model_mesh_refs
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_station_asset_identity import archive_reads, member_coverage
from za_native_trace_packs import INPUT


ZA_BASE = ('za_body', 'arc/ik_charamodel_pc_basemodelp0_base.trmdl.trpak', 'p0_base.trmdl', (4, 1))
ZA_FOOT = ('za_footwear', 'arc/ik_charamodel_pcp0_ftw0001_00_sockssneakersp0_ftw0001_00.trmdl.trpak',
           'p0_ftw0001_00.trmdl', (3, 1))
SV_FOOT = ('violet_footwear', 'arc/charamodel_pcp0_ftw0004_dressupp0_ftw0004_00_ftw00.trmdl.trpak',
           'p0_ftw0004_00_ftw00.trmdl', ())
PATH_LIMIT = 8192
PACK_CAP, MEMBER_CAP, REFERENCE_CAP = 1024 * 1024, 256 * 1024, 48
RESOURCE = re.compile(r'(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:trskl|trmsh|trmbf|trmtr|trmat|trmdl|trmdt|trmmt|'
                      r'tracp|tracl|tracn|tranm|trins|trsot|bfbs)')
ROLE = re.compile(r'(?:^|[_./-])(?:attach(?:ment)?|bind|bone|joint|rig|skeleton|skin|socket)(?=$|[0-9_./-])', re.I)


def exact_path(pack, leaf, model_keys, budget):
    root = 'ik_chara' if pack.startswith('arc/ik_chara') else 'chara'
    expected_tail = leaf + '.trpak'
    folder = pack.removeprefix(f'arc/{root}').removesuffix(expected_tail)
    if pack != f'arc/{root}{folder}{expected_tail}' or not re.fullmatch(r'model_[a-z0-9_]{1,32}', folder):
        raise ValueError('Unexpected avatar pack naming')
    matches = []
    count = 0
    # Pack names flatten directory separators. Try only the exact root, filename and three interior cuts.
    for size in range(4):
        for cuts in combinations(range(1, len(folder)), size):
            count += 1
            if count > PATH_LIMIT:
                raise ValueError('Avatar member path search limit')
            if count % 256 == 0:
                budget.check()
            bounds = (0, *cuts, len(folder))
            path = '/'.join((root, *(folder[i:j] for i, j in zip(bounds, bounds[1:])), leaf))
            if (key := fnv(path)) in model_keys:
                matches.append((path, key))
    if len(matches) != 1:
        raise ValueError(f'Expected one precise avatar member path for {pack}, found {len(matches)}')
    return matches[0]


def descriptor_refs(payload, logical, budget):
    root = _Reader(memoryview(payload), budget).root
    slots = [i for i, offset in enumerate(root.slots) if offset]
    mesh_count, mesh = model_mesh_refs(payload, logical) if 1 in slots else (0, {})
    literal = {word for word in checked_tokens(payload, budget) if RESOURCE.fullmatch(word)}
    references = set(mesh) | literal
    if len(references) > REFERENCE_CAP:
        raise ValueError('Avatar descriptor reference limit')
    pointers = {}
    for slot in slots:
        try:
            word = root.reader.raw_string(root.pointer(slot, required=True)).decode('ascii')
        except (UnicodeDecodeError, ValueError):
            budget.check()
            continue
        if word in references or ROLE.search(word):
            pointers[slot] = word
            if RESOURCE.fullmatch(word):
                references.add(word)
    if len(references) > REFERENCE_CAP:
        raise ValueError('Avatar descriptor reference limit')
    folder = PurePosixPath(logical).parent
    paths = {word: sorted({word, str(folder / word)}) for word in references}
    return {'present_root_slots': slots, 'mesh_reference_count': mesh_count,
            'direct_role_labels': {slot: word for slot, word in pointers.items() if word not in references}}, [
        {'literal': word, 'evidence': 'mesh_vector' if word in mesh else 'length_prefixed_descriptor_string',
         'root_string_slots': [slot for slot, value in pointers.items() if value == word], 'paths': paths[word]}
        for word in sorted(references)]


def directory_refs(queries, owners):
    exact = []
    for query in queries:
        hits = [(path, pack) for path in query['paths'] for pack in owners[fnv(path)]]
        if len(hits) == 1:
            path, pack = hits[0]
            exact.append({key: value for key, value in query.items() if key != 'paths'} | {
                'logical_path': path, 'member_hash': f'{fnv(path):016x}', 'owner_pack': pack})
    return {'exact_reference_owners': exact, 'references_without_unique_owner': len(queries) - len(exact)}


def audit(image, models, *, native, budget):
    stamp = source_stamp(image)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        traces = {run: archive_reads(run, archive.end - archive.start) for run in RUNS} if native else {}
        assert not archive.opened
        verified = []
        for role, pack, leaf, counts in models:
            start, size = archive.packs[fnv(pack)]
            if not 0 < size <= PACK_CAP:
                raise ValueError('Avatar descriptor pack byte limit')
            if tuple(sum(at == start and stop <= start + size for _, at, stop, _ in trace)
                     for trace in traces.values()) != counts:
                raise ValueError(f'Exact native pack-start witness changed for {pack}')
            _, _, members = archive.read_pack(pack)
            logical, key = exact_path(pack, leaf, members, budget)
            coverage = {run: member_coverage(archive, pack, logical, trace) for run, trace in traces.items()}
            if not all(coverage.values()):
                raise ValueError(f'Native encoded member coverage incomplete for {pack}')
            verified.append((role, pack, logical, key, coverage))
        owners = archive_members(image, stamp[0], {row[3] for row in verified}, budget)
        results, queries = {}, {}
        key_paths = {}
        for role, pack, logical, key, coverage in verified:
            if owners[key] != [pack]:
                raise ValueError(f'Avatar member has no exact unique directory owner for {pack}')
            entry, payload, error = read_member(archive, pack, key, MEMBER_CAP)
            if error or any(row['encoded_size'] != entry['encoded_bytes'] for row in coverage.values()):
                raise ValueError(f'Avatar descriptor decode failed for {pack}: {error}')
            row, queries[role] = descriptor_refs(payload, logical, budget)
            for query in queries[role]:
                for path in query['paths']:
                    path_key = fnv(path)
                    if key_paths.setdefault(path_key, path) != path:
                        raise ValueError('Avatar reference path hash collision')
            results[role] = {'logical_path': logical, 'archive_member': entry,
                             'native_encoded_member_coverage': coverage or None, **row}
        owners = archive_members(image, stamp[0], key_paths.keys(), budget) if key_paths else {}
        for role, row in results.items():
            row.update(directory_refs(queries[role], owners))
            if any(fnv(ref['owner_pack']) not in archive.packs for ref in row['exact_reference_owners']):
                raise ValueError('Avatar reference owner absent from archive index')
        if set(archive.opened) != {model[1] for model in models}:
            raise ValueError('Unexpected avatar pack payload was opened')
    if source_stamp(image) != stamp:
        raise ValueError('Avatar resource image changed during probe')
    return results


def self_test():
    for _, pack, leaf, _ in (ZA_BASE, ZA_FOOT, SV_FOOT):
        root = 'ik_chara' if pack.startswith('arc/ik_chara') else 'chara'
        flat = pack.removeprefix(f'arc/{root}').removesuffix(f'{leaf}.trpak')
        a, b = (f'{root}/{flat}/{leaf}', f'{root}/{flat[:7]}/{flat[7:]}/{leaf}')
        assert exact_path(pack, leaf, {fnv(b)}, _Budget()) == (b, fnv(b))
        try:
            exact_path(pack, leaf, {fnv(a), fnv(b)}, _Budget())
        except ValueError as error:
            assert 'found 2' in str(error)
        else:
            raise AssertionError('Accepted an ambiguous avatar path')
    paths = ('fixture/foot.trskl', 'alternate/foot.trskl')
    fixture = [{'literal': 'foot.trskl', 'paths': paths}]
    owners = {fnv(paths[0]): ['arc/first.trpak'], fnv(paths[1]): []}
    assert directory_refs(fixture, owners)['exact_reference_owners'][0]['logical_path'] == paths[0]
    assert not directory_refs(fixture, owners | {fnv(paths[1]): ['arc/second.trpak']})['exact_reference_owners']


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
        print('Avatar descriptor ownership fixture passed.')
        return
    prior = receipt(INPUT / 'story-avatar-shared-trace-02.json')
    if (tuple(prior['trace_runs']) != RUNS or prior['pack_payloads_read'] != 0
            or prior.get('native_capture_counts') != dict(zip(RUNS, (9, 8)))):
        raise ValueError('Expected verified shared native trace receipt')
    native_rows = {row['pack']: (row['opening_exact_start_reads'], row['reload_exact_start_reads'])
                   for rows in prior['shared_candidate_samples'].values() for row in rows}
    if any(native_rows.get(model[1]) != model[3] for model in (ZA_BASE, ZA_FOOT)):
        raise ValueError('Selected avatar models absent from the verified shared native trace')
    inputs = receipt(INPUT / 'input-receipt.json')
    if not all(inputs.get(key) is True for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected current offline inputs')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    rows = audit(INPUT / 'za/romfs.bin', (ZA_BASE, ZA_FOOT), native=True, budget=budget)
    rows.update(audit(INPUT / 'violet/extracted/v400/romfs/romfs.bin', (SV_FOOT,), native=False, budget=budget))
    report = {'models': rows, 'decoded_descriptors': len(rows), 'dependency_packs_opened': 0,
              'rig_skin_attachment_compatibility_verified': False, 'source_unchanged': True}
    with (INPUT / 'story-avatar-model-proof-01.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({role: {'mesh_references': row['mesh_reference_count'],
                            'exact_reference_owners': len(row['exact_reference_owners']),
                            'native_full_coverage': bool(row['native_encoded_member_coverage'])}
                      for role, row in rows.items()}), flush=True)


if __name__ == '__main__':
    main()
