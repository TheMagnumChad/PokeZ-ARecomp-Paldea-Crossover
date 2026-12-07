"""Reconcile numbered Violet terrain paths with the released owner directory."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import sys
from time import monotonic
from zipfile import ZipFile

STARTED = monotonic()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import violet_lighthouse_map_tile_coverage as coverage


source, compass = coverage.source, coverage.compass
require = coverage.require
COVERAGE_JOB = 'paldea-violet-lighthouse-map-tile-coverage-01'
COVERAGE_CHILD = '8c22017b62dce49d6fc07119b38c18f9a444bf034c370cedbdf72e6c629d733f'
COVERAGE_PROFILE = 'f3ff6a64c8eaf82db462f076650c29db948cb541501cab426f4c555bf2bb48b9'
ENVELOPE_JOB = 'paldea-violet-lighthouse-map-terrain-envelopes-01'
ENVELOPE_CHILD = '05249c0ea7e49d09df83b4eb5054e9ad10cba0559befb53c2b3ee3ca5b5d2a55'
ENVELOPE_PROFILE = 'bde9ddbf3b72a24b2d7881bf5bff09dcc5a74552618d669abb39630837868dae'
AXIS = range(16)


def closed_report(job, child_sha, profile_sha):
    root = source.PRIVATE / 'runs' / job
    profile = source.metadata(root / 'profile.json', profile_sha)
    require((profile['label'], profile['status'], profile['exit_code']) == (job, 'passed', 0)
            and profile['lease_released'] is profile['all_children_exited'] is True,
            'A retained terrain admission did not pass and release.')
    return source.metadata(root / 'child.log', child_sha)


def admission():
    coverage.admission()
    baseline = closed_report(COVERAGE_JOB, COVERAGE_CHILD, COVERAGE_PROFILE)
    envelopes = closed_report(ENVELOPE_JOB, ENVELOPE_CHILD, ENVELOPE_PROFILE)
    require(baseline['kind'] == 'violet_lighthouse_numbered_tile_membership'
            and baseline['compass_numbered_literals']['literal_count'] == 54
            and baseline['archive_members_opened_count'] == 0
            and envelopes['kind'] == 'violet_lighthouse_terrain_member_envelope_census'
            and (envelopes['stock_owner'], tuple(envelopes['stock_owner_interval']), envelopes['member_count'])
            == (coverage.OWNER, coverage.EXTENT, coverage.STOCK_KEYS)
            and envelopes['retained_descriptor_child_sha256'] == coverage.CHILD
            and envelopes['signed_exact_read_ordinal'] == 1573
            and envelopes['declared_decoded_byte_counts'] == {'8296': 2, '159848': 144}
            and envelopes['only_decoded_member']['classification'] == 'consistent_with_1x1_fallback',
            'The sealed terrain directory or envelope proof changed.')
    return baseline


def numbered_path(i, j):
    stem = f'ymap_ter_small_{i:02d}_{j:02d}'
    return f'{source.PREFIX}{stem}/{stem}.bntx'


def reconcile(keys, compass_rows):
    candidates = {source.fnv(numbered_path(i, j)): (i, j) for i in AXIS for j in AXIS}
    require(len(candidates) == len(AXIS) ** 2 and coverage.ROLE_1X1 not in candidates
            and coverage.ROLE_1X1 in keys, 'The exact 1x1 key or numbered-name hash space changed.')
    compass_keys = {source.fnv(path): pair for path, pair, _ in compass_rows}
    require(len(compass_keys) == 54 and compass_keys.keys() <= keys
            and all(candidates.get(key) == pair for key, pair in compass_keys.items()),
            'A sealed Compass numbered name is absent or outside the bounded grid.')
    matched = keys & candidates.keys()
    pairs = {candidates[key] for key in matched}
    grid = coverage.census(pairs)
    first, second = grid['first_index_range'], grid['second_index_range']
    holes = [(i, j) for i in range(first[0], first[1] + 1) for j in range(second[0], second[1] + 1) if (i, j) not in pairs]
    return {'searched_suffix_axes': [[AXIS.start, AXIS.stop - 1]] * 2,
            'candidate_name_count': len(candidates), 'matched_numbered_grid': grid, 'holes_in_matched_bounds': holes,
            'complete_matched_numeric_rectangle': not holes,
            'compass_anchored_matches': coverage.census(compass_keys.values()),
            'additional_numbered_name_match_count': len(matched) - len(compass_keys),
            'numbered_names_absent_from_owner_count': len(candidates) - len(matched),
            'stock_owner_keys_unassigned_after_numbered_matches': len(keys) - len(matched),
            'stock_owner_keys_unassigned_excluding_exact_1x1': len(keys) - len(matched) - 1,
            'member_dimensions_or_geographic_layout_verified': False}


def probe():
    baseline = admission()
    budget = source._Budget()
    budget.deadline = STARTED + 1.55
    donor_before, stock_before = compass.stamp(compass.ZIP), source.stamp(source.IMAGE)
    require(donor_before[0] == compass.ZIP_SIZE and stock_before[0] == source.ROMFS_SIZE,
            'The sealed directory inputs changed extent.')
    with compass.ZIP.open('rb') as stream:
        # Authenticate the previously witnessed ZIP bytes. Only the directory is parsed.
        require(file_digest(stream, 'sha256').hexdigest() == compass.ZIP_SHA, 'The sealed Compass archive changed.')
        budget.check()
        with ZipFile(stream) as directory:
            rows = coverage.literals(directory.infolist())
    with source.IMAGE.open('rb') as stream:
        keys = coverage.indexed_stock_keys(stream, budget)
    anchored = coverage.comparison(rows, keys)
    require(all(anchored[key] == baseline[key] for key in anchored), 'The exact released Compass directory intersection changed.')
    result = reconcile(keys, rows)
    require(compass.stamp(compass.ZIP) == donor_before and source.stamp(source.IMAGE) == stock_before,
            'A sealed directory input changed.')
    budget.check()
    return {'kind': 'violet_lighthouse_terrain_numbered_name_reconciliation',
            'stock_owner': coverage.OWNER, 'stock_owner_interval': coverage.EXTENT, 'member_key_count': len(keys),
            'envelope_child_sha256': ENVELOPE_CHILD, 'coverage_child_sha256': COVERAGE_CHILD,
            'member_bodies_opened_or_decoded': 0, **result}


def self_test():
    anchor = [(numbered_path(i, j), (i, j), source.LITERAL_DECLARED_BYTES)
              for i in range(9) for j in range(1, 7)]
    grid = {source.fnv(numbered_path(i, j)) for i in range(12) for j in range(12)}
    stock = grid | {coverage.ROLE_1X1, 1}
    report = reconcile(stock, anchor)
    assert report['matched_numbered_grid'] == {'literal_count': 144, 'first_index_range': [0, 11],
                                              'second_index_range': [0, 11], 'unlisted_suffix_pairs_in_range': 0}
    assert report['complete_matched_numeric_rectangle'] and report['additional_numbered_name_match_count'] == 90
    assert report['stock_owner_keys_unassigned_excluding_exact_1x1'] == 1
    report = reconcile(stock - {source.fnv(numbered_path(9, 9))} | {2}, anchor)
    assert report['holes_in_matched_bounds'] == [(9, 9)] and not report['complete_matched_numeric_rectangle']
    try:
        reconcile(stock - {source.fnv(numbered_path(6, 1))} | {2}, anchor)
    except ValueError:
        pass
    else:
        raise AssertionError('A missing exact Compass anchor was accepted.')
    print('Synthetic complete rectangle, one-hole rectangle and missing Compass anchor checks passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--dry-admission', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        self_test()
    elif args.dry_admission:
        admission()
        print('Released directory and envelope admissions passed without opening either source archive.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
