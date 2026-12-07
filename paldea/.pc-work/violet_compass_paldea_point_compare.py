"""Compare one exact Compass Paldea encounter-point table with the original Violet table."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
from struct import pack
import sys
from time import monotonic
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_violet_encounter_setting_member import verified_source
from violet_compass_encounter_compat import ZIP, ZIP_SHA, ZIP_SIZE
from violet_poco_encounter_point_projection import GENERIC, parser_contract, point_rows
from violet_poco_encounter_policy import (Archive, IMAGE, OWNER, POCO_KEY, POCO_SHA, PROJECTION, PROJECTION_SHA,
                                         SPAN, Schema, _Budget, exact_member, exact_report, fnv, source_stamp)
from violet_poco_heightmap_patch import POINT_STAGE_SHA, POINT_XYZ_SHA
from violet_native_collision_relocation_audit import sealed_json
from violet_scene_enrollment_attribution import require
from za_native_scene_delivery import ingredient
from za_poco_spawner_transform import INGREDIENT, LEVELS, OBJECT_NAME, SELECTORS, TRANSFORM_REPORT_SHA


LOGICAL = 'world/data/encount/point_data/point_data/encount_data_100000.bin'
MEMBER = 'romfs/' + LOGICAL
COMPASS_WIDTH, COMPASS_CRC = 1_491_216, 0xef796785
STOCK_ENCODED, STOCK_WIDTH, STOCK_ROWS = 747_005, 1_733_760, 72_239


def original(budget):
    source = exact_report(PROJECTION, PROJECTION_SHA)
    stock, = (row for row in source['members'] if row['member_fnv'] == f'{POCO_KEY:016x}')
    require(source['kind'] == 'violet_poco_encounter_point_projection' and source['owner'] == OWNER
            and source['schema_sha256'] == GENERIC[3] and source['complete_candidate_count'] == 4
            and (stock['status'], stock['encoded_bytes'], stock['decoded_size_declared'], stock['decoded_sha256'],
                 stock['counts']['point_rows']) == ('complete_point_schema_projection', STOCK_ENCODED, STOCK_WIDTH,
                                                  POCO_SHA, STOCK_ROWS)
            and fnv(LOGICAL) == POCO_KEY, 'compass_paldea_original_point_witness_changed')
    point = sealed_json(ingredient(INGREDIENT) / 'receipt.json', POINT_STAGE_SHA)
    require(point['kind'] == 'private_poco_encounter_spawner_point_tables' and point['reserved_object_name'] == OBJECT_NAME
            and point['transform_preflight_sha256'] == TRANSFORM_REPORT_SHA and point['point_xyz_sha256'] == POINT_XYZ_SHA,
            'compass_paldea_exact_reserved_poco_point_witness_changed')
    stamp, _ = verified_source()
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'compass_paldea_exact_stock_owner_range_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        schema_key, schema_width, _, digest = GENERIC
        reflection = Schema(exact_member(archive, schema_key, schema_width, digest))
        payload = exact_member(archive, POCO_KEY, STOCK_WIDTH, POCO_SHA, STOCK_ENCODED)
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == stamp,
                'compass_paldea_exact_one_owner_scope_or_source_changed')
    return payload, reflection


def compass():
    stamp = source_stamp(ZIP)
    require(stamp[0] == ZIP_SIZE, 'compass_paldea_supplied_zip_size_changed')
    with ZIP.open('rb') as stream:
        require(file_digest(stream, 'sha256').hexdigest() == ZIP_SHA, 'compass_paldea_supplied_zip_digest_changed')
        with ZipFile(stream) as archive:
            listing = archive.infolist()
            require(len(listing) <= 4096, 'compass_paldea_zip_directory_bound')
            row, = (entry for entry in listing if entry.filename.casefold() == MEMBER.casefold())
            require(row.filename == MEMBER and (row.file_size, row.CRC) == (COMPASS_WIDTH, COMPASS_CRC)
                    and not row.flag_bits & 1, 'compass_paldea_exact_loose_point_metadata_changed')
            with archive.open(row) as source:
                payload = source.read(COMPASS_WIDTH + 1)
    require(len(payload) == COMPASS_WIDTH and source_stamp(ZIP) == stamp, 'compass_paldea_loose_point_or_zip_changed')
    return payload


def compare(before, after, anchor_sha):
    stock, donor = Counter(before), Counter(after)
    common = stock & donor
    anchor, = (row for row in stock if sha256(pack('<3f', *row[0])).hexdigest() == anchor_sha)
    require(stock[anchor] == 1 and anchor[1:] == (LEVELS, SELECTORS), 'compass_paldea_original_reserved_point_not_unique')
    xyz = anchor[0]
    same_xyz = sum(count for (position, _, _), count in donor.items() if position == xyz)
    same_xz = sum(count for (position, _, _), count in donor.items() if (position[0], position[2]) == (xyz[0], xyz[2]))
    exact = donor[anchor]
    if exact:
        status = 'exact_point_retained_unique' if same_xyz == exact == 1 else 'exact_point_retained_with_other_rows_here'
    elif same_xyz:
        status = 'same_xyz_different_point_metadata'
    elif same_xz:
        status = 'same_xz_only_different_height'
    else:
        status = 'no_exact_xyz_or_xz_match'
    return {'stock_rows': stock.total(), 'compass_rows': donor.total(), 'identical_rows': common.total(),
            'stock_only_rows': (stock - donor).total(), 'compass_only_rows': (donor - stock).total(),
            'stock_duplicate_rows': stock.total() - len(stock), 'compass_duplicate_rows': donor.total() - len(donor),
            'reserved_poco_point': {'status': status, 'exact_compass_rows': exact, 'same_xyz_compass_rows': same_xyz,
                                    'same_xz_compass_rows': same_xz}}


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 40
    modified = compass()
    stock, reflection = original(budget)
    contract = parser_contract(reflection)
    result = compare(point_rows(stock, budget, contract), point_rows(modified, budget, contract), POINT_XYZ_SHA)
    require(result['stock_rows'] == STOCK_ROWS, 'compass_paldea_original_typed_point_count_changed')
    print(json.dumps({'kind': 'compass_paldea_point_compare', 'zip_sha256': ZIP_SHA, 'zip_loose_member': MEMBER,
                      'stock_point_member_key': f'{POCO_KEY:016x}', 'stock_point_sha256': POCO_SHA,
                      'typed_point_schema_sha256': GENERIC[3], 'original_projection_sha256': PROJECTION_SHA,
                      'reserved_point_receipt_sha256': POINT_STAGE_SHA, **result,
                      'runtime_point_selection_or_area_delivery_verified': False, 'payload_output_bytes': 0},
                     allow_nan=False), flush=True)


def self_test():
    anchor = ((1.0, 2.0, 3.0), LEVELS, SELECTORS)
    other = ((4.0, 5.0, 6.0), (1, 2), (1, 2, 3))
    same_position = (anchor[0], (4, 6), SELECTORS)
    lifted = ((1.0, 3.0, 3.0), LEVELS, SELECTORS)
    proof = sha256(pack('<3f', *anchor[0])).hexdigest()
    result = compare([anchor, other, other], [same_position, other, lifted], proof)
    assert (result['identical_rows'], result['stock_only_rows'], result['compass_only_rows'], result['stock_duplicate_rows']) == (1, 2, 2, 1)
    assert result['reserved_poco_point'] == {'status': 'same_xyz_different_point_metadata', 'exact_compass_rows': 0,
                                              'same_xyz_compass_rows': 1, 'same_xz_compass_rows': 2}
    assert compare([anchor], [anchor], proof)['reserved_poco_point']['status'] == 'exact_point_retained_unique'
    assert compare([anchor], [lifted], proof)['reserved_poco_point']['status'] == 'same_xz_only_different_height'
    print('Synthetic typed-row multiset, duplicate coverage, and exact reserved-point classifications passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
