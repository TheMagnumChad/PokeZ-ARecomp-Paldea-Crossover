"""Read only stock envelopes of the four exact MissionInfo and ClubRoomBoardInfo members."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
import json

import violet_compass_fixed_symbol_inventory as source
from violet_scene_dependencies import Archive


JOB = 'paldea-violet-compass-blueberry-board-inventory-01'
RECEIPT = '05ae44d4d9289e122a488e5d19cc2b321301f74ef2d05a935819f7709dec4dc1'
OWNER = 'arc/worlddataclubMissionDifficultyWeightAdvanced.bin.trpak'
PACK_CAP = 1 << 20
BOARD = 'world/data/club/ClubRoomBoardInfo/ClubRoomBoardInfo_array'
MISSION = 'world/data/club/MissionInfo/MissionInfo_array'
KEYS = {BOARD + '.bin': 0x55b03f1f9882d9e8, BOARD + '.bfbs': 0x7adca8b05ad2bec4,
        MISSION + '.bin': 0xd333107cc0dae7c4, MISSION + '.bfbs': 0xd4803dfbc28cd178}
DONOR = {'romfs/' + BOARD + '.bin': (3560, 712, '680b818a'),
         'romfs/' + MISSION + '.bin': (2848, 798, 'a7ace0c0')}


def admission():
    files = source.admit()
    run = source.PRIVATE / 'runs' / JOB
    status = source.metadata(run / 'profile.json')
    receipt = source.metadata(run / 'child.log', RECEIPT)
    source.require((status['label'], status['status'], status['exit_code']) == (JOB, 'passed', 0)
                   and status['all_children_exited'] is True and status['lease_released'] is True
                   and receipt['kind'] == 'violet_compass_blueberry_board_inventory' and receipt['zip_sha256'] == source.ZIP_SHA
                   and receipt['violet_index_receipt_sha256'] == source.INDEX_SHA and receipt['violet_version'] == '4.0.0'
                   and receipt['zip_member_bodies_opened'] == receipt['stock_pack_bodies_opened'] == 0,
                   'The exact released original table and schema inventory changed')
    donor = {row['member']: (row['uncompressed_bytes_declared'], row['compressed_bytes_declared'], row['crc32_declared'])
             for row in receipt['zip_named_table_leads']}
    stock = {row['candidate_path']: (row['member_fnv'], row['indexed_owners'], row['loose_indexed'])
             for row in receipt['stock_literal_or_schema_sibling_keys']}
    expected = {path: (f'{key:016x}', [OWNER], False) for path, key in KEYS.items()}
    source.require(donor == DONOR and stock == expected and all(source.fnv(path) == key for path, key in KEYS.items()),
                   'An exact admitted Compass member or its one original owner changed')
    return files['arc/data.trpfs']


def envelopes(archive, archive_extent):
    owner_extent = archive.packs.get(source.fnv(OWNER))
    source.require((archive.start, archive.end - archive.start) == archive_extent
                   and owner_extent is not None and 0 < owner_extent[1] <= PACK_CAP,
                   'The exact MissionInfo/ClubRoomBoardInfo owner is outside its conservative archive bound')
    archive.read_pack(OWNER, maximum_width=PACK_CAP)
    rows = {}
    for path, key in KEYS.items():
        meta, payload = archive.member(OWNER, key, decode=False)
        source.require(payload is None and (meta is None or (meta['member_hash'] == f'{key:016x}'
                       and meta['encoding'] in ('stored', 'oodle', 'unknown'))), 'An exact member envelope or codec class changed')
        rows[path] = {field: meta[field] for field in ('encoded_bytes', 'decoded_size_declared', 'encoding')} if meta else None
    source.require(set(archive.opened) == {OWNER} and archive.total_read == owner_extent[1],
                   'The original stock inventory opened an unapproved additional pack')
    return list(owner_extent), rows


def probe():
    deadline = STARTED + source.TIME_LIMIT
    extent = admission()
    before = source.stamp(source.IMAGE)
    source.require(before[0] == source.ROMFS_SIZE and monotonic() < deadline, 'The original source or one-second scope changed')
    budget = source._Budget()
    budget.deadline = deadline
    with source.IMAGE.open('rb') as stream:
        owner, members = envelopes(Archive(source.IMAGE, stream, budget), extent)
    source.require(source.stamp(source.IMAGE) == before and monotonic() < deadline, 'The original source changed or the metadata deadline expired')
    return {'kind': 'violet_compass_blueberry_board_envelopes', 'inventory_receipt_sha256': RECEIPT,
            'stock_owner': OWNER, 'stock_owner_extent': owner, 'stock_members': members,
            'decoded_members': 0, 'zip_opened': False}


def self_test():
    class Fixture:
        start, end = 512, 8 << 20
        packs = {source.fnv(OWNER): (8192, 4096)}

        def read_pack(self, name, *, maximum_width):
            assert (name, maximum_width) == (OWNER, PACK_CAP)
            self.opened, self.total_read = {OWNER: True}, 4096

        def member(self, name, key, *, decode):
            assert name == OWNER and key in KEYS.values() and decode is False
            return {'member_hash': f'{key:016x}', 'encoded_bytes': 120, 'decoded_size_declared': 480, 'encoding': 'oodle'}, None

    instance = Fixture()
    extent, rows = envelopes(instance, (instance.start, instance.end - instance.start))
    assert extent == [8192, 4096] and len(rows) == 4 and all(row['encoding'] == 'oodle' for row in rows.values())
    instance.packs = {source.fnv(OWNER): (8192, PACK_CAP + 1)}
    try:
        envelopes(instance, (instance.start, instance.end - instance.start))
    except ValueError:
        pass
    else:
        raise AssertionError('An oversized original owner was admitted')
    print('Four decode-disabled exact envelopes and conservative owner bound passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--check-inputs', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe()), flush=True)
    elif args.check_inputs:
        admission()
        print(json.dumps({'inventory_receipt_sha256': RECEIPT, 'exact_stock_member_keys': len(KEYS)}), flush=True)
    else:
        self_test()
