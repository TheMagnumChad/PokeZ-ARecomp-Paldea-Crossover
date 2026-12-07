"""Check only the four fixed-table gaps against the eligible restored Compass wild roster."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

import violet_compass_encounter_compat as wild
import violet_compass_fixed_symbol_missing_keys as fixed


join, inventory = fixed.join, fixed.inventory
FIXED_JOB = 'paldea-violet-compass-fixed-symbol-missing-keys-01'
WILD_JOB = 'paldea-violet-compass-encounter-roster-restore-01'
WILD_RECEIPT = 'ca942824cc08c6a8db1e503a467bb3e7a300f829c857ac4e35916c80e5acdaab'
RESTORED_SHA = 'ccb59fe415370fa2d478f84264042aa7078db4abc8cd56bbc79b2e227bc1009c'
RESTORED_BYTES = 139_048
RESTORED_FORM = (665, 18)
NATIVE_JOB = 'paldea-violet-reference-compass-restored-table-read-01'
NATIVE_RECEIPT = '265dd772e895ff0d911be0536d7f1065c7fc57ba03dd98da1ce82fb7fc992a41'
REQUIRED_ELIGIBLE = {'': 589, '_su1': 258, '_su2': 335}


def admission(fixed_receipt):
    if fixed_receipt is None:
        path = join.PRIVATE / 'runs' / FIXED_JOB / 'child.log'
        join.require(path.resolve(strict=True) == path and 0 < path.stat().st_size <= 16 << 10,
                     'Expected the bounded released fixed-key result')
        fixed_receipt = sha256(path.read_bytes()).hexdigest()
    join.require(re.fullmatch('[0-9a-f]{64}', fixed_receipt) is not None, 'Expected the exact released fixed-key receipt SHA-256')
    miss = join.released(FIXED_JOB, fixed_receipt)
    findings = miss['missing_species_forms']
    keys = [tuple(row['species_form']) for row in findings]
    join.require(miss['kind'] == 'violet_compass_fixed_symbol_missing_keys' and miss['prior_nested_receipt_sha256'] == fixed.RECEIPT
                 and len(keys) == len(set(keys)) == 4 and keys == sorted(keys)
                 and all(len(key) == 2 and type(key[0]) is int and 0 <= key[0] <= 0xffff
                         and type(key[1]) is int and -0x8000 <= key[1] < 0x8000 for key in keys)
                 and all(row['dev_id_zero'] == (key[0] == 0)
                         and row['stock_source_rows'] == row['original_table_keys_retained'] ==
                         row['original_table_keys_with_changed_species_form'] > 0 for key, row in zip(keys, findings, strict=True)),
                 'The exact four released fixed forms or source-row coverage changed')
    stock = join.released(WILD_JOB, WILD_RECEIPT)
    base = stock['restored_base']
    restored = wild.ROSTER_STAGE / wild.BASE_PATH
    join.require(stock['kind'] == 'compass_exact_wild_table_schema_preflight' and stock['zip_sha256'] == inventory.ZIP_SHA
                 and (Path(base['path']), base['bytes'], base['sha256'], base['combined_base_rows']) ==
                 (restored, RESTORED_BYTES, RESTORED_SHA, REQUIRED_ELIGIBLE[''])
                 and len(stock['tables']) == len(wild.TABLES) == 3,
                 'The sealed restored base or exact Compass wild table set changed')
    from violet_compass_spewpa_poco_nearby import released
    native = released(NATIVE_JOB, NATIVE_RECEIPT, final_line=True)
    join.require((native['kind'], native['restored_roster_sha256'], native['full_native_exact_byte_coverage'],
                  native['whole_file_native_hash_observed']) ==
                 ('violet_restored_compass_base_native_byte_delivery', RESTORED_SHA, RESTORED_BYTES, True),
                 'The released native Violet byte-delivery witness changed')
    return fixed_receipt, keys, restored, stock


def payloads(restored, receipt):
    base_before, zip_before = inventory.stamp(restored), inventory.stamp(wild.ZIP)
    join.require(base_before[0] == RESTORED_BYTES and zip_before[0] == wild.ZIP_SIZE, 'The exact staged wild source sizes changed')
    with restored.open('rb') as base:
        first = base.read(RESTORED_BYTES + 1)
    join.require(len(first) == RESTORED_BYTES and sha256(first).hexdigest() == RESTORED_SHA, 'The restored eligible base table changed')
    payload = {'': first}
    with wild.ZIP.open('rb') as stream:
        join.require(file_digest(stream, 'sha256').hexdigest() == wild.ZIP_SHA, 'The exact supplied Compass wild archive changed')
        with ZipFile(stream) as archive:
            listing = archive.infolist()
            join.require(len(listing) <= 4096, 'The exact Compass wild archive left its directory bound')
            for (suffix, width, crc, _), admitted in zip(wild.TABLES[1:], receipt['tables'][1:], strict=True):
                stem = 'pokedata' + suffix
                name = f'romfs/world/data/encount/pokedata/{stem}/{stem}_array.bin'
                join.require((admitted['loose_member'], admitted['payload_bytes'], admitted['zip_crc32']) ==
                             (name, width, f'{crc:08x}'), 'An exact sealed Compass DLC wild member changed')
                entry, = (entry for entry in listing if entry.filename.casefold() == name.casefold())
                join.require((entry.filename, entry.file_size, entry.CRC) == (name, width, crc) and not entry.flag_bits & 1,
                             'The exact original Compass DLC wild directory entry changed')
                with archive.open(entry) as source:
                    contents = source.read(width + 1)
                join.require(len(contents) == width, 'An exact Compass DLC wild member left its byte extent')
                payload[suffix] = contents
    join.require(inventory.stamp(restored) == base_before and inventory.stamp(wild.ZIP) == zip_before,
                 'An admitted wild source changed during the read')
    return payload


def found(keys, eligible):
    return [{'species_form': list(key), 'eligible_rows': {label: len(rows.get(key, [])) for label, rows in eligible.items()},
             'present_in_any_eligible_wild_table': any(key in rows for rows in eligible.values())} for key in keys]


def required_form(eligible):
    row, = found((RESTORED_FORM,), eligible)
    join.require(row['eligible_rows']['base'] == 1, 'Expected one eligible restored Spewpa form 18 row in the base roster')
    return row


def probe(fixed_receipt):
    deadline = STARTED + join.TIME_LIMIT
    fixed_receipt, keys, restored, receipt = admission(fixed_receipt)
    original = payloads(restored, receipt)
    schemas, _ = wild.stock_schemas()
    budget = inventory._Budget()
    budget.deadline = deadline
    eligible = {}
    for (suffix, _, _, _), admitted in zip(wild.TABLES, receipt['tables'], strict=True):
        schema, digest = schemas[suffix]
        join.require(digest == admitted['stock_schema_sha256'] and schema.root_name == admitted['stock_schema_root'],
                     'An exact admitted original species/edition reflection changed')
        shape, eligible[suffix or 'base'] = wild.reflected_shape(original[suffix], schema, budget)
        join.require(shape['edition_union_eligible'] == REQUIRED_ELIGIBLE[suffix], 'An eligible wild table count changed')
    preserved = required_form(eligible)
    join.require(monotonic() < deadline, 'The one-second exact eligible wild membership proof expired')
    return {'kind': 'violet_compass_fixed_species_wild_membership', 'missing_fixed_keys_receipt_sha256': fixed_receipt,
            'restored_wild_roster_receipt_sha256': WILD_RECEIPT, 'wild_tables': ['restored_base', 'supplied_su1', 'supplied_su2'],
            'required_preserved_form': preserved, 'restored_base_sha256': RESTORED_SHA,
            'violet_native_byte_delivery_receipt_sha256': NATIVE_RECEIPT,
            'missing_fixed_keys_in_eligible_wild_roster': found(keys, eligible), 'runtime_spawn_or_placement_verified': False}


def self_test():
    keys = [(0, 0), (4, 0), (5, 2), (6, 1)]
    result = found(keys, {'base': {(4, 0): [1, 2]}, '_su1': {(5, 2): [3]}, '_su2': {(4, 0): [4]}})
    assert result[0]['eligible_rows'] == {'base': 0, '_su1': 0, '_su2': 0} and not result[0]['present_in_any_eligible_wild_table']
    assert result[1]['eligible_rows'] == {'base': 2, '_su1': 0, '_su2': 1} and result[1]['present_in_any_eligible_wild_table']
    assert required_form({'base': {RESTORED_FORM: [1]}})['species_form'] == [665, 18]
    for base in ({(665, 0): [1]}, {RESTORED_FORM: [1, 2]}):
        try:
            required_form({'base': base, '_su1': {RESTORED_FORM: [3]}})
        except ValueError:
            continue
        raise AssertionError('A missing or duplicate restored base row qualified.')
    print('Target-only eligible wild membership and independent regional row counts passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    parser.add_argument('--fixed-receipt-sha256')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe(args.fixed_receipt_sha256)), flush=True)
    else:
        self_test()
