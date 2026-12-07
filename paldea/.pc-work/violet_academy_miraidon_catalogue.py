"""Join only Violet's Miraidon catalogue rows to the retained Academy ride and walk reads."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compare_violet_za_encounter_keys as catalogue
import violet_academy_miraidon_subrange_join as retained
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_asset_identity import member_coverage


CATALOGUE = '94bb51b37b22617de05193e0c0a15bf04bf1b12e1ca53cbda7144fd02ae472ad'
FORMAT_JOB = 'paldea-compare-violet-za-encounter-keys-04'
FORMAT_SHA = 'e9c5040a4eb2af31af92ac0974ce65548f19bfbaf224f70cc082cb1be89a38d4'
PAIR_JOB = 'paldea-violet-academy-miraidon-subrange-join-01'
PAIR_SHA = 'cd2712ff259ede81bdd3118d25efd22a5ab0189643d30752ad1c14e212cf5ab9'
SPECIES = 1008  # National Pokédex number. This selects a family, not the ride's active form.
MAX_FORMS, MAX_LOOKUPS, MAX_JOIN_PACKS = 12, 48, 12
ROLES = ('configuration', 'controllers', 'skeletons')


def controls():
    old = released_report(PAIR_JOB, PAIR_SHA)
    prior = released_report(FORMAT_JOB, FORMAT_SHA)['violet_model_owners_for_missing_poco_keys']
    positive, = (row for row in prior['exact_original_model_owner_by_key'] if row['species_form'] == [915, 0])
    retained.require(prior['catalogue_sha256'] == CATALOGUE and positive['logical_model'].startswith('pokemon/data/pm1019/')
                     and old['mount_receipt_sha256'] == retained.MOUNT_SHA and old['walk_receipt_sha256'] == retained.WALK_SHA
                     and old['candidate_count'] == 0 and old['actor_or_rider_binding_verified'] is False,
                     'miraidon_catalogue_retained_controls_changed')
    probe = retained.json_input(retained.PROBE / 'receipt.json')
    retained.require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
                     == ('violet_reference_pack_trace_relink', retained.STOCK_BUILD_ID, retained.PACK_ARCHIVE, True),
                     'miraidon_catalogue_exact_ride_probe_changed')
    kind = 'violet_native_reference_bedroom_route'
    mpath, mount, mounted, mstat = retained.replay(retained.MOUNT, retained.MOUNT_SHA, kind, 1120, retained.CONTROLS, probe)
    wpath, walk, walked, wstat = retained.replay(retained.WALK, retained.WALK_SHA, kind, 1083, retained.CONTROLS[::2], probe)
    mcut = retained.cuts(mpath, mount, mstat, retained.MOUNT_FRAMES)
    wcut = retained.cuts(wpath, walk, wstat, retained.WALK_FRAMES)
    retained.require(mount['baseline'] == walk['baseline'] and mount['bound_sha256'] == walk['bound_sha256']
                     and walk['archive_trace']['trace_sha256'] == retained.WALK_TRACE_SHA
                     and old['coarse_png_write_window_ms'] == {'walk': wcut, 'mounted': mcut},
                     'miraidon_catalogue_same_seed_or_visual_bound_changed')

    def upto(rows, cut):
        return [(i, start, start + width, ms) for i, (_, start, width, ms) in enumerate(rows, 1) if ms <= cut]

    reads = {'mounted_before_plus': upto(mounted, mcut[0]), 'mounted_through_idle': upto(mounted, mcut[1]),
             'mounted_through_movement': upto(mounted, mcut[2]), 'on_foot_through_movement': upto(walked, wcut[2])}
    return reads, mount['bound_sha256']['source_romfs_index'], positive['logical_model']


def model_path(row):
    path = catalogue.raw_path(row, 1)
    if path is None or not catalogue.MODEL_PATH.fullmatch(path):
        raise ValueError('unsupported_exact_catalogue_model_path')
    return 'pokemon/data/' + path.decode('ascii')


def family_rows(index):
    chosen = [(key, index[key]) for key in sorted(index) if key[0] == SPECIES]
    retained.require(len(chosen) <= MAX_FORMS, 'miraidon_catalogue_species_form_limit')
    retained.require(all(len(values) == 1 for _, values in chosen), 'miraidon_catalogue_selected_form_is_ambiguous')
    return [(key, values[0]) for key, values in chosen]


def declarations(rows):
    grouped = {}
    for key, row in rows:
        logical = model_path(row)
        deps = catalogue.direct_catalogue_dependencies(row, logical)
        grouped[key] = [('model', {logical}), *((role, options) for role in ROLES for options in deps[role].values())]
    keys = {catalogue.fnv(path) for records in grouped.values() for _, options in records for path in options}
    retained.require(len(keys) <= MAX_LOOKUPS, 'miraidon_catalogue_exact_dependency_lookup_limit')
    return grouped, keys


def unique_path(options, found):
    matches = [(path, pack) for path in sorted(options) for pack in found[catalogue.fnv(path)]]
    return matches[0] if len(matches) == 1 else None


def observe_asset(archive, role, candidates, found, reads):
    match = unique_path(candidates, found)
    if match is None:
        return {'role': role, 'outcome': 'exact_directory_path_missing_or_ambiguous'}
    path, owner = match
    start, width = archive.packs[catalogue.fnv(owner)]
    owner_overlap = {phase: any(lo < start + width and hi > start for _, lo, hi, _ in rows) for phase, rows in reads.items()}
    record = {'role': role, 'logical_path': path, 'owner': owner, 'owner_bytes': width, 'owner_overlap': owner_overlap}
    if not any(owner_overlap.values()):
        return record | {'outcome': 'entire_owner_absent_through_reviewed_frames'}
    if (width > catalogue.MAX_PACK or owner not in archive.opened
            and (len(archive.opened) >= MAX_JOIN_PACKS or archive.total_read + width > 16 << 20)):
        return record | {'outcome': 'owner_interval_only_exact_member_bound_withheld'}
    archive.read_pack(owner, maximum_width=catalogue.MAX_PACK)
    member, _ = archive.member(owner, catalogue.fnv(path), decode=False)
    retained.require(member and member['encoded_bytes'] > 0, 'miraidon_catalogue_exact_resource_member_missing')
    evidence = {phase: member_coverage(archive, owner, path, rows) if owner_overlap[phase] else None for phase, rows in reads.items()}
    return record | {'outcome': 'exact_member_interval_checked', 'member_hash': member['member_hash'],
                     'encoded_bytes': member['encoded_bytes'], 'member_full_coverage': {phase: value is not None for phase, value in evidence.items()},
                     'first_read_ordinal_in_each_complete_phase': {phase: value['baseline_reads'][0]['ordinal'] for phase, value in evidence.items() if value}}


def probe():
    reads, expected_index, control = controls()
    image = catalogue.VIOLET_IMAGE
    retained.require(image == retained.IMAGE, 'miraidon_catalogue_original_image_identity_changed')
    index, _ = retained.bounded(image.parent / 'index.json', 64 << 20)
    retained.require(sha256(index).hexdigest() == expected_index, 'miraidon_catalogue_exact_source_index_changed')
    stamp = catalogue.source_stamp(image)
    budget = catalogue._Budget()
    budget.deadline = monotonic() + 15
    source_keys = {catalogue.fnv(path): path for path in catalogue.VIOLET_CATALOGUE_PATHS}
    directory = catalogue.archive_members(image, stamp[0], set(source_keys), budget)
    (member_key, owner), = [(key, item) for key, owners in directory.items() for item in owners]
    with image.open('rb') as stream:
        archive = catalogue.Archive(image, stream, budget)
        archive.read_pack(owner, maximum_width=catalogue.MAX_PACK)
        entry, data, reason = catalogue.read_member(archive, owner, member_key, 512 << 10)
        retained.require(reason is None and entry['decoded_sha256'] == CATALOGUE, 'miraidon_catalogue_exact_original_member_changed')
        rows = catalogue.catalogue_rows(catalogue.tables(data, budget, 1))
        check, = rows[(915, 0)]
        retained.require(model_path(check) == control, 'miraidon_catalogue_real_known_species_positive_control_changed')
        selected, keys = declarations(family_rows(rows))
        directory = catalogue.archive_members(image, stamp[0], keys, budget) if keys else {}
        results = [{'original_catalogue_species_form': key,
                    'typed_resources': [observe_asset(archive, role, paths, directory, reads) for role, paths in resources]}
                   for key, resources in selected.items()]
    retained.require(catalogue.source_stamp(image) == stamp, 'miraidon_catalogue_source_changed_during_read')
    return {'kind': 'violet_miraidon_one_species_exact_catalogue_coverage', 'known_national_pokedex_number': SPECIES,
            'original_catalogue_path': source_keys[member_key], 'original_catalogue_owner': owner,
            'original_catalogue_sha256': CATALOGUE, 'retained_ride_walk_report_sha256': PAIR_SHA,
            'independent_lechonk_catalogue_control_reproduced': True, 'forms': results,
            'active_form_collision_animation_pose_or_rider_socket_verified': False}


def self_test():
    assert family_rows({(1007, 0): ['other'], (SPECIES, 2): ['x'], (SPECIES, 0): ['base']}) == [((SPECIES, 0), 'base'), ((SPECIES, 2), 'x')]
    paths = ('pokemon/data/model.trskl', 'pokemon/data/sub/model.trskl')
    owners = {catalogue.fnv(paths[0]): [], catalogue.fnv(paths[1]): ['known']}
    assert unique_path(paths, owners) == (paths[1], 'known')
    owners[catalogue.fnv(paths[0])] = ['another']
    assert unique_path(paths, owners) is None
    try:
        family_rows({(SPECIES, 0): ['x', 'duplicate']})
    except ValueError:
        pass
    else:
        raise AssertionError('Accepted an ambiguous species-form property row')
    print('Exact species selection, unique logical resource resolution and duplicate refusal checked.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
