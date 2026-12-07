"""Join only the corrected Miraidon stem's named owner intervals to sealed ride and walk traces."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import violet_academy_miraidon_catalogue as catalogue
from compare_violet_za_encounter_keys import VIOLET_IMAGE, source_stamp
from story_avatar_catalog import RIDE_ACTOR_PREFIXES, RIDE_ACTOR_TYPES
from violet_poco_path_owner_delta import contiguous_coverage
from za_native_trace_packs import load_archive_index


JOB = 'paldea-violet-academy-miraidon-catalogue-01'
SEAL = '6c4f3f55aa263df6438d6c35fc03dd77d38c56dccf6cd504400eb441f7613d88'
STEM = 'pm1112'
BASE = 'pokemon/data/pm1112/pm1112_00_00/pm1112_00_00.trmdl'
BASE_OWNER = 'arc/pokemondatapm1112pm1112_00_00pm1112_00_00_00500_damage01.traef.trpak'
BASE_BYTES = 2732032
STEM_TOKEN = re.compile(r'pm1112(?=$|[_.\-/]|pm1112)')
DECLARED_NAME_PAIR = re.compile(r'pm1112_([0-9]{2}_[0-9]{2})(?=$|[_.\-/]|pm1112)')
CONTAINERS = RIDE_ACTOR_TYPES | {'trmdt', 'trpokecfg', 'tracl', 'tracn', 'tracs', 'tracm', 'traef', 'bntx', 'trmmt'}
MAX_FAMILY, MAX_REPORTED = 128, 12
CUTS = {'mounted_before_plus': 3780, 'mounted_through_idle': 4080,
        'mounted_through_movement': 4680, 'on_foot_through_movement': 4680}


def admission():
    prior = catalogue.released_report(JOB, SEAL)
    form, = prior['forms']
    model, = [item for item in form['typed_resources'] if item['role'] == 'model']
    catalogue.retained.require(prior['kind'] == 'violet_miraidon_one_species_exact_catalogue_coverage'
                               and prior['known_national_pokedex_number'] == catalogue.SPECIES
                               and prior['original_catalogue_sha256'] == catalogue.CATALOGUE
                               and prior['retained_ride_walk_report_sha256'] == catalogue.PAIR_SHA
                               and prior['active_form_collision_animation_pose_or_rider_socket_verified'] is False
                               and form['original_catalogue_species_form'] == [1008, 0]
                               and (model['logical_path'], model['owner'], model['owner_bytes']) == (BASE, BASE_OWNER, BASE_BYTES)
                               and model['owner_overlap'] == dict.fromkeys(CUTS, False), 'miraidon_exact_new_stem_receipt_changed')


def named_family(name):
    if not name or not name.startswith(RIDE_ACTOR_PREFIXES) or not STEM_TOKEN.search(name) or not name.endswith('.trpak'):
        return None
    suffix = name.removesuffix('.trpak').rsplit('.', 1)[-1]
    if suffix not in CONTAINERS:
        return None
    return suffix, sorted(set(DECLARED_NAME_PAIR.findall(name)))


def coverage(rows, start, stop):
    overlaps = [(ordinal, lo, hi) for ordinal, lo, hi, _ in rows if lo < stop and hi > start]
    if not overlaps:
        return {'coverage': 'absent'}
    complete = contiguous_coverage((max(lo, start) - start, min(hi, stop) - start) for _, lo, hi in overlaps) == stop - start
    return {'coverage': 'complete' if complete else 'partial', 'first_overlap_ordinal': overlaps[0][0],
            'whole_range_seen': any(lo == start and hi == stop for _, lo, hi in overlaps)}


def join(starts, names, archive_size, reads):
    catalogue.retained.require(set(reads) == set(CUTS) and len(starts) == len(names) + 1
                               and starts[-1] <= archive_size
                               and all(0 <= lo < hi <= archive_size for rows in reads.values() for _, lo, hi, _ in rows),
                               'miraidon_exact_stem_trace_or_index_bounds_changed')
    family = [(name, starts[i], starts[i + 1], shape) for i, name in enumerate(names) if (shape := named_family(name))]
    catalogue.retained.require(len(family) <= MAX_FAMILY
                               and len({name for name, _, _, _ in family}) == len(family), 'miraidon_exact_stem_owner_count_or_identity_ambiguous')
    base = [(lo, hi) for name, lo, hi, _ in family if name == BASE_OWNER]
    catalogue.retained.require(len(base) == 1 and base[0][1] - base[0][0] == BASE_BYTES
                               and all(coverage(rows, *base[0])['coverage'] == 'absent' for rows in reads.values()),
                               'miraidon_exact_ordinary_owner_boundary_changed')
    relevant, complete_candidates = [], []
    for name, start, stop, (suffix, pairs) in family:
        phases = {key: coverage(rows, start, stop) for key, rows in reads.items()}
        if all(row['coverage'] == 'absent' for row in phases.values()):
            continue
        status = {key: row['coverage'] for key, row in phases.items()}
        candidate = (status['mounted_before_plus'] == status['on_foot_through_movement'] == 'absent'
                     and status['mounted_through_movement'] == 'complete')
        row = {'owner': name, 'container_name_suffix': suffix, 'form_like_name_pairs': pairs, 'owner_bytes': stop - start,
               'coverage_by_phase': phases, 'mounted_only_complete_owner': candidate}
        relevant.append(row)
        if candidate:
            complete_candidates.append(name)
    catalogue.retained.require(len(relevant) <= MAX_REPORTED, 'miraidon_exact_stem_observed_owner_report_limit')
    return {'named_stem_owners_by_suffix': dict(sorted(Counter(shape[0] for _, _, _, shape in family).items())),
            'observed_stem_owners': relevant, 'mounted_only_complete_owner_names': complete_candidates}


def probe():
    admission()
    reads, expected_index, _ = catalogue.controls()
    image = VIOLET_IMAGE
    catalogue.retained.require(image == catalogue.retained.IMAGE, 'miraidon_exact_stem_source_identity_changed')
    index, _ = catalogue.retained.bounded(image.parent / 'index.json', 64 << 20)
    catalogue.retained.require(sha256(index).hexdigest() == expected_index, 'miraidon_exact_stem_source_index_changed')
    stamp = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    catalogue.retained.require(starts[-1] <= size and source_stamp(image) == stamp, 'miraidon_exact_stem_archive_changed')
    report = join(starts, names, size, reads)
    return {'kind': 'violet_miraidon_exact_stem_matched_owner_coverage', 'catalogue_identity_receipt_sha256': SEAL,
            'canonical_miraidon_stem': STEM, 'ordinary_model_owner_absent_in_all_phases': True,
            'coarse_capture_endpoints': CUTS, 'pack_payloads_opened': 0,
            'active_ride_form_model_animation_or_socket_verified': False, **report}


def self_test():
    assert named_family(BASE_OWNER) == ('traef', ['00_00'])
    assert named_family('arc/charamotionride_pm1112_98_00.tracn.trpak') == ('tracn', ['98_00'])
    assert named_family('arc/pokemodellookuppm11120_98_00.trskl.trpak') is None
    assert named_family('arc/worldpm1112_98_00.trmdl.trpak') is None
    assert named_family('arc/pokemodellookuppm1007_98_00.trmdl.trpak') is None
    assert coverage([(1, 20, 24, 0), (2, 24, 32, 1)], 20, 32) == {'coverage': 'complete', 'first_overlap_ordinal': 1, 'whole_range_seen': False}
    assert coverage([(1, 19, 33, 0)], 20, 32)['whole_range_seen'] is False
    assert coverage([(1, 20, 24, 0)], 20, 32)['coverage'] == 'partial'
    lo, hi = 16 + BASE_BYTES, 40 + BASE_BYTES
    motion = 'arc/pokemodelpm1112_98_00.trskl.trpak'
    phases = dict.fromkeys(CUTS, []) | {'mounted_through_movement': [(1, lo, hi, 1)]}
    result = join((16, lo, hi), (BASE_OWNER, motion), hi, phases)
    assert result['mounted_only_complete_owner_names'] == [motion]
    phases['mounted_before_plus'] = [(1, lo, hi, 0)]
    assert not join((16, lo, hi), (BASE_OWNER, motion), hi, phases)['mounted_only_complete_owner_names']
    print('Exact stem and suffix guards, whole versus combined coverage, optional variant names and startup exclusion passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
