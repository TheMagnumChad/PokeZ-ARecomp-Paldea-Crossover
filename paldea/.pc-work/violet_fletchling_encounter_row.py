"""Check one stock Fletchling key in the already verified Violet species member."""

from argparse import ArgumentParser
import json
from struct import pack_into
from time import monotonic

from violet_lechonk_encounter_row import (
    Archive, IMAGE, OWNER, PRIVATE, SPAN, VERSION_SLOT, _Budget, _Reader,
    accepted_source, exact_report, fingerprinted_members, fnv, inspect_rows, read_member, source_stamp,
)


LECHONK_REPORT = PRIVATE / 'runs/paldea-violet-lechonk-encounter-row-01/child.log'
LECHONK_SHA = '64d35849448a94ddcc808074484ac72d36e2b4214914f5238444d88e5e545472'
CATALOGUE_REPORT = PRIVATE / 'mega-delibird-integration-01/model-target-identity.json'
CATALOGUE_SHA = 'b60ac1887bdacc7c903705de1807a4df429bb5cd72d6d1849ea6956e0db65eff'
DELIVERY_REPORT = PRIVATE / 'runs/paldea-unified-za-stock-fletchling-parameter-delivery-02/child.log'
DELIVERY_SHA = 'aa197c5abe408731895873c8bfce4004dcc4ef58929e06ca9888b6be958cddf4'
MEMBER_KEY, MEMBER_SIZE = 0x9486A89DCC92E372, 58_984
MEMBER_SHA = 'a3258be9e7a9a31970b7cb9597716ed14840b5a70062944246a2074a987e6b09'
STOCK_KEY = (661, 0)
MODEL = 'pm0753/pm0753_00_00/pm0753_00_00.trmdl'


def prerequisites():
    lechonk = exact_report(LECHONK_REPORT, LECHONK_SHA)
    positive, = [row for row in lechonk['members'] if row['target_numeric_rows'] == 1]
    if (lechonk['target_numeric_devid'], lechonk['owner_bytes_opened'], positive) != (915, SPAN[1], {
        'member_key': f'{MEMBER_KEY:016x}', 'decoded_width': MEMBER_SIZE, 'packed_fingerprint_verified': True,
        'status': 'verified_encounter_row_shape', 'decoded_sha256': MEMBER_SHA, 'rows_checked': 449,
        'edition_shape_controls': 403, 'target_numeric_rows': 1, 'candidate_resource_slots': [],
    }):
        raise ValueError('The exact positive Violet Lechonk row changed')
    catalogue = exact_report(CATALOGUE_REPORT, CATALOGUE_SHA)
    stock = [row for row in catalogue['catalogue_rows'] if tuple(row['key']) == STOCK_KEY]
    delivery = exact_report(DELIVERY_REPORT, DELIVERY_SHA)
    model = delivery['paths']['stock_fletchling_model']
    if (tuple(catalogue['fletchling_key']) != STOCK_KEY or stock != [{'key': list(STOCK_KEY), 'model': MODEL}]
            or delivery['kind'] != 'za_stock_fletchling_parameter_delivery'
            or model['logical_path'] != 'ik_pokemon/data/' + MODEL
            or {run: row['whole_request_ordinals'] for run, row in model['observed_reads'].items()}
            != {'stock-wild-field-lock-01': [1571], 'stock-wild-throw-01': [1571]}):
        raise ValueError('The verified stock Z-A Fletchling identity changed')
    return positive


def select_row(payload, budget):
    reader = _Reader(memoryview(payload), budget)
    rows = [reader.table(at) for at in reader.root.vector(0, 449, required=True)]
    found = [(ordinal, row) for ordinal, row in enumerate(rows) if row.scalar(0, 'H') == STOCK_KEY[0]]
    if len(found) != 1:
        return {'status': 'absent_in_exact_member' if not found else 'ambiguous_numeric_rows',
                'numeric_matches': len(found)}
    ordinal, row = found[0]
    version = row.child(VERSION_SLOT)
    return {'status': 'unique_devid_in_exact_member', 'numeric_matches': 1, 'row_ordinal_zero_based': ordinal,
            'devid': row.scalar(0, 'H'),
            # Tera sv_census.c identifies two default-false booleans under slot 28.
            'edition_predicate': None if version is None else {
                name: {'enabled': version.boolean(slot), 'explicitly_stored': bool(version.field(slot, 1))}
                for slot, name in enumerate(('A', 'B'))},
            'source_form': None,
            'untyped_present_row_slots': [slot for slot, at in enumerate(row.slots) if at and slot not in (0, VERSION_SLOT)]}


def main():
    positive = prerequisites()
    accepted_source()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 15
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('The exact previously observed species owner changed')
        data, reader, members = archive.read_pack(OWNER, maximum_width=SPAN[1])
        if len(members) != 44 or fingerprinted_members(data, reader, members).get(MEMBER_SIZE) != MEMBER_KEY:
            raise ValueError('The exact species member fingerprint or owner inventory changed')
        member, payload, error = read_member(archive, OWNER, MEMBER_KEY, MEMBER_SIZE)
        if (error is not None or payload is None or len(payload) != MEMBER_SIZE
                or member['decoded_sha256'] != MEMBER_SHA or len(archive.opened) != 1 or archive.total_read != SPAN[1]):
            raise ValueError('The bounded source member or read scope changed')
        count, editions, lechonk = inspect_rows(payload, budget)
        if (count, editions, lechonk) != (positive['rows_checked'], positive['edition_shape_controls'], [{}]):
            raise ValueError('The exact species schema or positive control changed')
        source = select_row(payload, budget)
    if source_stamp(IMAGE) != before:
        raise ValueError('The original Violet archive changed')
    print(json.dumps({'kind': 'violet_fletchling_species_row_preflight', 'stock_za_species_form_key': STOCK_KEY,
                      'stock_za_model_path': 'ik_pokemon/data/' + MODEL, 'source': source,
                      'violet_member_key': f'{MEMBER_KEY:016x}', 'violet_member_decoded_sha256': MEMBER_SHA,
                      'positive_lechonk_row_reproduced': True, 'decoded_member_count': 1,
                      'source_form_verified': False, 'area_encounter_group_verified': False,
                      'native_za_spawn_registration_verified': False}, allow_nan=False), flush=True)


def self_test():
    def fixture(*ids):
        blob = bytearray(32 + 96 * len(ids))
        pack_into('<IHHH', blob, 0, 12, 6, 8, 4)
        pack_into('<iII', blob, 12, 8, 4, len(ids))
        for ordinal, devid in enumerate(ids):
            at = 32 + 96 * ordinal
            ref = 24 + 4 * ordinal
            pack_into('<I', blob, ref, at + 64 - ref)
            pack_into('<HHH', blob, at, 62, 12, 4)
            pack_into('<H', blob, at + 60, 8)
            pack_into('<iHHI', blob, at + 64, 64, devid, 0, 12)
            pack_into('<HHHHiB', blob, at + 76, 8, 8, 4, 0, 8, 1)
        return bytes(blob)

    result = select_row(fixture(915, 661), _Budget())
    assert result['row_ordinal_zero_based'] == 1 and result['source_form'] is None
    assert result['edition_predicate'] == {'A': {'enabled': True, 'explicitly_stored': True},
                                           'B': {'enabled': False, 'explicitly_stored': False}}
    assert select_row(fixture(915), _Budget())['status'] == 'absent_in_exact_member'
    assert select_row(fixture(661, 661), _Budget()) == {'status': 'ambiguous_numeric_rows', 'numeric_matches': 2}
    print('Fletchling species row selection, edition predicates, absence, and ambiguity passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
