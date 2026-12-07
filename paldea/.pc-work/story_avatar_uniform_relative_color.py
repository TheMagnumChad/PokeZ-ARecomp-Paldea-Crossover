"""Resolve only the previously observed Violet top color's relative texture path."""

from hashlib import sha256
import json
from pathlib import PurePosixPath
import sys

from story_avatar_uniform_material_probe import MATERIAL
from story_avatar_uniform_trace import IMAGE, RUNS, bounded, pack_observation, pinned, retained_trace
from violet_mother_model_closure import asset_candidates
from violet_scene_dependencies import _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, load_archive_index


COLOR_RUN = 'paldea-story-avatar-uniform-cloth-color-binding-01'
COLOR_SHA = '79f02ec7a242e4e5c441ff6442af7b286bde279592e73ba20eb51c00dea16565'
MOTHER_SHA = '380cb52e6d3fe981ce2548c2a84fbbe36c6c3ae5cb3c047af0079e8f5c6d3b4c'
LITERAL = '../../share/cm_drs0000_00_tops02_00_alb/cm_drs0000_00_tops02_00_alb.bntx'
LOGICAL = 'chara/share/cm_drs0000_00_tops02_00_alb/cm_drs0000_00_tops02_00_alb.bntx'


def admission():
    mother = pinned(INPUT / 'violet-native-mother-model-closure-01.json', MOTHER_SHA)['material']
    colors = mother['texture_directory_links']
    relative = [row for row in colors if row['literal'].startswith('../../share/')]
    folder = str(PurePosixPath(mother['logical_path']).parent)
    if (mother['remaining_binding_refusals'] or len(colors) != 33 or not relative
            or any(row['status'] != 'unique_directory_owner'
                   or asset_candidates(row['literal'], folder=folder) != [row['logical_path']]
                   or row['member_hash'] != f'{fnv(row["logical_path"]):016x}' for row in relative)):
        raise ValueError('Native Mother relative-texture lookup control changed')
    prior = pinned(PRIVATE / 'runs' / COLOR_RUN / 'child.log', COLOR_SHA)
    witnessed = [row for row in prior['violet_tops02_binding_tables'] if row['direct_text'].get('0') == 'BaseColorMap']
    if (prior['kind'] != 'exact_uniform_top_color_binding_preflight' or prior['exact_violet_color_owner'] is not None
            or prior['payloads_written'] != 0 or prior['textures_decoded'] != 0
            or witnessed != [{'ordinal': 0, 'inline_bytes': 12, 'present_slots': [0, 1],
                              'direct_text': {'0': 'BaseColorMap', '1': LITERAL},
                              'shares_table_with_other_material_row': False}]
            or prior['exact_za_color_owner']['status'] != 'unique_directory_owner'
            or asset_candidates(LITERAL, folder=str(PurePosixPath(MATERIAL).parent)) != [LOGICAL]):
        raise ValueError('Exact donor color slot or native target witness changed')
    return len(relative), prior['exact_za_color_owner']


def main():
    relative_records, stock = admission()
    traces = {label: retained_trace(label, digests) for label, digests in RUNS.items()}
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if {value[2] for value in traces.values()} != {sha256(index).hexdigest()}:
        raise ValueError('Native Violet traces no longer match the mounted index')
    before, key = source_stamp(IMAGE), fnv(LOGICAL)
    owners = archive_members(IMAGE, before[0], {key}, _Budget())[key]
    witness, coverage = None, {}
    if len(owners) == 1:
        starts, names, size, _ = load_archive_index(IMAGE)
        if any(subject != PACK_ARCHIVE.encode('ascii') or not width or at + width > size
               for rows, _, _ in traces.values() for subject, at, width, _ in rows):
            raise ValueError('Retained uniform trace subject or archive range changed')
        matches = [i for i, name in enumerate(names) if name == owners[0]]
        if len(matches) == 1:
            i, = matches
            witness = {'owner_pack': owners[0], 'indexed_interval': [starts[i], starts[i + 1]]}
            coverage = {run: pack_observation(rows, starts[i], starts[i + 1], cuts)
                        for run, (rows, cuts, _) in traces.items()}
    if source_stamp(IMAGE) != before:
        raise ValueError('Read-only directory input changed')
    print(json.dumps({'kind': 'violet_uniform_exact_relative_top_color_owner', 'prior_binding_receipt_sha256': COLOR_SHA,
                      'mother_proven_relative_controls': relative_records, 'observed_literal': LITERAL, 'logical_path': LOGICAL,
                      'member_fnv': f'{key:016x}', 'directory_owner_count': len(owners), 'indexed_pack': witness,
                      'native_pack_read_witnesses': coverage, 'stock_base_color_target': stock,
                      'member_encoding_format_or_compatibility_verified': False, 'pack_payloads_opened': 0},
                     allow_nan=False, separators=(',', ':')), flush=True)


def self_test():
    count, _ = admission()
    folder = str(PurePosixPath(MATERIAL).parent)
    assert count > 0 and asset_candidates(LITERAL, folder=folder) == [LOGICAL]
    try:
        asset_candidates('../../../../escape.bntx', folder=folder)
    except ValueError:
        pass
    else:
        raise AssertionError('Archive escape was admitted')
    assert asset_candidates('example.bntx', folder=folder) != [LOGICAL]
    print(json.dumps({'native_mother_relative_path_controls': count, 'uniform_exact_join_passed': True,
                      'escaping_path_refused': True, 'game_payloads_opened': 0}, allow_nan=False))


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit('Unexpected argument')
