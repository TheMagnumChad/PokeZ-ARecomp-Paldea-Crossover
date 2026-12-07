"""Check two candidate Violet English monsname paths in the original directory only."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import monotonic


STARTED = monotonic()
STEM = 'message/dat/English/common/monsname'
CANDIDATES = (f'{STEM}.tbl', f'{STEM}.dat')


def owner_join(table, data):
    if len(table) > 1 or len(data) > 1:
        return 'ambiguous_index_entry', None
    if not table or not data:
        return 'missing_index_entry', None
    if table[0] != data[0]:
        return 'split_indexed_owners', None
    owner = table[0]
    if re.fullmatch(r'arc/[A-Za-z0-9_.-]{1,220}\.trpak', owner) is None:
        raise ValueError('The matched owner is outside the Violet pack path format')
    return 'same_unique_indexed_owner', owner


def probe():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from violet_retained_field_owners import IMAGE, RECEIPT_SHA, bounded, fingerprints, require
    from violet_scene_selector import DATA, MiB, _Budget, archive_members, fnv
    from violet_scene_stage import source_stamp
    from violet_scene_station_assets import receipt

    deadline = STARTED + .85
    stock = fingerprints()
    setup = receipt(DATA / 'input-receipt.json')
    require(setup['violet_version'] == '4.0.0'
            and all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')),
            'The exact Violet 4.0.0 offline input changed')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * MiB)
    index_sha = sha256(index).hexdigest()
    require(index_sha == stock['bound_sha256']['source_romfs_index'] and monotonic() < deadline,
            'The sealed Violet source index or one-second audit deadline changed')

    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = deadline
    keys = {path: fnv(path) for path in CANDIDATES}
    require(len(set(keys.values())) == 2, 'The two candidate directory keys collide')
    hits = archive_members(IMAGE, before[0], keys.values(), budget)
    status, owner = owner_join(*(hits[key] for key in keys.values()))
    require(source_stamp(IMAGE) == before and monotonic() < deadline,
            'The Violet source stamp or one-second audit deadline changed')
    return {'kind': 'violet_compass_stock_english_monsname_owner', 'violet_version': '4.0.0',
            'native_source_receipt_sha256': RECEIPT_SHA, 'source_romfs_index_sha256': index_sha,
            'candidate_members': [{'logical_path': path, 'fnv64': f'{key:016x}',
                                   'indexed_hit_count': len(hits[key])} for path, key in keys.items()],
            'status': status, 'same_unique_indexed_owner': owner, 'pack_payloads_opened': 0,
            'label_or_dat_rows_parsed': 0, 'devid_row_usage_verified': False}


def self_test():
    table = 'arc/synthetic.tbl.trpak'
    other = 'arc/other.tbl.trpak'
    assert owner_join([table], [table]) == ('same_unique_indexed_owner', table)
    assert owner_join([table], [other]) == ('split_indexed_owners', None)
    assert owner_join([table], []) == owner_join([], [table]) == ('missing_index_entry', None)
    assert owner_join([table, table], [table]) == ('ambiguous_index_entry', None)
    try:
        owner_join(['../outside.trpak'], ['../outside.trpak'])
    except ValueError as error:
        assert str(error) == 'The matched owner is outside the Violet pack path format'
    else:
        raise AssertionError('An out-of-scope owner name was accepted')
    print('Same-owner, split, missing, duplicate, and invalid-owner controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
