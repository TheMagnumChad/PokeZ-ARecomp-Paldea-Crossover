"""Count exact Compass tile literals that share one released stock owner index."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from mmap import ACCESS_READ, ALLOCATIONGRANULARITY, mmap
from pathlib import Path
import re
from struct import pack_into
import sys
from time import monotonic
from zipfile import ZipFile, ZipInfo

STARTED = monotonic()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import numeric_vector, vector
import violet_compass_fixed_symbol_inventory as compass
import violet_lighthouse_map_tile_owners as source


OWNER = 'arc/applitexymap_ter_smallymap_ter_small_1x1ymap_ter_small_1x1.bntx.trpak'
EXTENT = (662_120_080, 1_478_832)
ROLE_1X1 = 0x920510999948E7CB
STOCK_KEYS = 146
JOB = 'paldea-violet-lighthouse-map-tile-descriptors-01'
CHILD = '69485b9dac35add48c1561e0ad3e3c2466769777f1adf8096d9d8b1af024d0a2'
PROFILE = 'a9b0b43051313e1f3bdb36686d84b58df9fb205f215c9783e1a261464c31c893'
TILE = re.compile(r'romfs/appli/tex/ymap_ter_small/(?P<stem>ymap_ter_small_(?P<first>[0-9]{2})_(?P<second>[0-9]{2}))/(?P=stem)\.bntx\Z')
require = source.require


def admission():
    compass.admit()
    _, reads = source.admission()
    root = source.PRIVATE / 'runs' / JOB
    profile = source.metadata(root / 'profile.json', PROFILE)
    receipt = source.metadata(root / 'child.log', CHILD)
    fallback = receipt['owner_name_derived_1x1_candidate']
    require((profile['label'], profile['status'], profile['exit_code']) == (JOB, 'passed', 0)
            and profile['lease_released'] is profile['all_children_exited'] is True
            and receipt['kind'] == 'violet_lighthouse_stock_map_tile_descriptors'
            and receipt['stock_owner'] == OWNER and tuple(receipt['owner_trpfs_offset_and_width']) == EXTENT
            and receipt['signed_whole_owner_read_ordinal'] == 1573
            and source.coverage(reads, EXTENT)['same_extent_first_ordinals'] == [1573]
            and receipt['other_unassigned_pack_member_key_count'] + len(source.TILES) + 1 == STOCK_KEYS
            and fallback['same_pack_key_present'] is True and fallback['member_fnv64'] == f'{ROLE_1X1:016x}',
            'The exact closed stock tile catalogue or read witness changed.')
    for row, (path, key) in zip(receipt['tiles'], source.TILES, strict=True):
        require(row['logical_path'] == path and row['member']['member_hash'] == f'{key:016x}'
                and row['descriptor_status'] == 'verified_header_and_name_binding'
                and tuple(row['texture_descriptor'][field] for field in ('width', 'height', 'format')) == (300, 300, 0x2001),
                'The exact admitted stock tile descriptor identity changed.')


def literals(listing):
    require(len(listing) <= 4096, 'Compass central directory exceeds the count bound.')
    rows = []
    for item in listing:
        match = TILE.fullmatch(item.filename)
        if match is None:
            continue
        require(not item.flag_bits & 1 and 0 < item.file_size <= 1 << 20, 'The exact numbered tile extent is unsupported.')
        if len(rows) == 256:
            raise ValueError('The exact numbered tile family exceeds its bound.')
        suffix = (int(match['first']), int(match['second']))
        rows.append((item.filename.removeprefix('romfs/'), suffix, item.file_size))
    folded = {path.casefold() for path, _, _ in rows}
    occurrences = sum(item.filename.casefold().removeprefix('romfs/') in folded for item in listing)
    require(len(rows) == len(folded) == occurrences, 'Duplicate or case-aliased exact tile literals.')
    return rows


def pack_keys(payload, budget, expected):
    root = compass._Reader(payload, budget).root
    count, _ = vector(root, 0, 8, 256)
    files, _ = vector(root, 1, 4, 256)
    require(count == files == expected, 'The exact stock pack key/count vectors changed.')
    keys = frozenset(numeric_vector(root, 0))
    require(len(keys) == count, 'The exact stock pack repeats a member key.')
    return keys


def indexed_stock_keys(stream, budget):
    archive = source.Archive(source.IMAGE, stream, budget)
    require(archive.start == source.PACK_EXTENT[0] and archive.end - archive.start == source.PACK_EXTENT[1]
            and archive.packs.get(source.fnv(OWNER)) == EXTENT and not archive.opened and archive.total_read == 0,
            'The exact Lighthouse stock owner extent changed.')
    absolute = archive.start + EXTENT[0]
    aligned = absolute - absolute % ALLOCATIONGRANULARITY
    delta = absolute - aligned
    # Only the two directory vectors are dereferenced. No member descriptor or body is read here.
    with mmap(stream.fileno(), delta + EXTENT[1], access=ACCESS_READ, offset=aligned) as mapped:
        with memoryview(mapped)[delta:] as owner:
            return pack_keys(owner, budget, STOCK_KEYS)


def census(indices):
    if not indices:
        return {'literal_count': 0, 'first_index_range': None, 'second_index_range': None, 'unlisted_suffix_pairs_in_range': None}
    first, second = zip(*indices, strict=True)
    lo, hi = (min(first), min(second)), (max(first), max(second))
    return {'literal_count': len(indices), 'first_index_range': [lo[0], hi[0]], 'second_index_range': [lo[1], hi[1]],
            'unlisted_suffix_pairs_in_range': (hi[0] - lo[0] + 1) * (hi[1] - lo[1] + 1) - len(indices)}


def comparison(rows, keys):
    admitted = {path: (suffix, size) for path, suffix, size in rows}
    require(len(admitted) == len(rows) and all(path in admitted and admitted[path][1] == source.LITERAL_DECLARED_BYTES
            and source.fnv(path) == key and key in keys for path, key in source.TILES)
            and ROLE_1X1 in keys, 'An exact named source or 1x1 index witness changed.')
    numbered = {source.fnv(path): suffix for path, (suffix, _) in admitted.items()}
    require(len(numbered) == len(rows) and ROLE_1X1 not in numbered, 'The exact numbered literals collide in the stock hash convention.')
    shared = numbered.keys() & keys
    return {'compass_numbered_literals': census(tuple(numbered.values())),
            'exact_shared_stock_owner': {'name': OWNER, 'numbered_tile_roles': census(tuple(numbered[key] for key in shared)),
                'indexed_1x1_role_count': 1, 'member_key_count': len(keys), 'unassigned_member_keys': len(keys) - len(shared) - 1},
            'compass_literals_outside_this_owner_count': len(numbered) - len(shared)}


def probe():
    admission()
    budget = source._Budget()
    budget.deadline = STARTED + 1.55
    donor_before, stock_before = compass.stamp(compass.ZIP), source.stamp(source.IMAGE)
    require(donor_before[0] == compass.ZIP_SIZE and stock_before[0] == source.ROMFS_SIZE, 'The sealed inputs changed size.')
    with compass.ZIP.open('rb') as stream:
        require(file_digest(stream, 'sha256').hexdigest() == compass.ZIP_SHA, 'The exact supplied Compass archive changed.')
        budget.check()
        with ZipFile(stream) as directory:
            rows = literals(directory.infolist())
    with source.IMAGE.open('rb') as stream:
        keys = indexed_stock_keys(stream, budget)
    result = comparison(rows, keys)
    require(compass.stamp(compass.ZIP) == donor_before and source.stamp(source.IMAGE) == stock_before,
            'A sealed input changed during the metadata audit.')
    budget.check()
    return {'kind': 'violet_lighthouse_numbered_tile_membership', **result, 'archive_members_opened_count': 0,
            'stock_owner_witnessed_complete_read_ordinal': 1573, 'geographic_coverage_verified': False}


def self_test():
    listing = []
    for path, _ in source.TILES:
        entry = ZipInfo('romfs/' + path)
        entry.file_size = source.LITERAL_DECLARED_BYTES
        listing.append(entry)
    hypothetical = 'ymap_ter_small_07_03'
    outward = ZipInfo(f'romfs/{source.PREFIX}{hypothetical}/{hypothetical}.bntx')
    outward.file_size = 64
    decoy = ZipInfo(f'romfs/{source.PREFIX}{hypothetical}/ymap_ter_small_07_04.bntx')
    decoy.file_size = 64
    rows = literals([*listing, outward, decoy])
    keys = [*(key for _, key in source.TILES), ROLE_1X1, 91]
    payload = bytearray(104)
    pack_into('<I', payload, 0, 16)
    pack_into('<4H', payload, 8, 8, 12, 4, 8)
    pack_into('<3I', payload, 16, 8, 12, 52)
    pack_into('<I5Q', payload, 32, 5, *keys)
    pack_into('<I', payload, 76, 5)
    with mmap(-1, len(payload)) as mapped:
        mapped.write(payload)
        with memoryview(mapped)[:] as view:
            parsed = pack_keys(view, source._Budget(), 5)
    result = comparison(rows, parsed)
    assert result['compass_numbered_literals']['unlisted_suffix_pairs_in_range'] == 2
    assert result['exact_shared_stock_owner']['numbered_tile_roles']['literal_count'] == 3
    assert result['exact_shared_stock_owner']['unassigned_member_keys'] == result['compass_literals_outside_this_owner_count'] == 1
    try:
        literals([*listing, listing[0]])
    except ValueError:
        pass
    else:
        raise AssertionError('A repeated numbered literal was accepted.')
    print('Synthetic exact-family filtering, stock key vector, owner intersection, and numeric suffix hole counts passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--dry-admission', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.dry_admission:
        admission()
        print('Exact closed Compass and Violet admissions passed without opening either source container.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
