"""Read the sealed stock native Spewpa base and restored-form evolution records."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_enrollment_attribution import require
from za_native_hotel_saved_pose_compare import released_report
from za_native_snorunt_evolution_rule import (
    Archive, CONTENT_SHA, CONTENT_SOURCE, EVO_SLOT, INPUT, LEVEL, MAX_ROWS, MEMBER_SHA, MEMBER_SIZE, OWNER, PACK_SIZE,
    PERSONAL, PERSONAL_REPORT_SHA, _Budget, _Reader, bounded_bytes, evolution_entries, fnv, key_index, level_rule,
    read_member, source_stamp,
)


PERSONAL_JOB = 'paldea-unified-za-lechonk-personal-01'
TARGET_JOB = 'paldea-za-compass-restored-form-target-02'
TARGET_SHA = '3fa5e4bb5c243eadc2b57642b7af8da50c5c5b10313f35d97e92379f788e43e6'
SNORUNT_JOB = 'paldea-unified-za-stock-snorunt-rule-01'
SNORUNT_SHA = '97ffeb4e32c6d2b3fd8d40ea2806783324d8d73a60466d5d33bd81d674f0d6a9'
BASE, RESTORED, EXPECTED = (665, 0), (665, 18), (666, 18)


def key_routes(rows, key):
    row = rows[key]
    stored = row.pointer(EVO_SLOT) is not None
    routes = []
    for threshold, method, *arguments, species, form in evolution_entries(row) if stored else ():
        target = (species, form)
        require(method != LEVEL or 1 <= threshold <= 100, 'compass_spewpa_invalid_stock_level_threshold')
        routes.append({'method_id': method, 'level_threshold': threshold if method == LEVEL else None,
                       'target_key_as_stored': list(target), 'exact_target_personal_key_present': target in rows,
                       'uninterpreted_arguments_all_zero': not any(arguments)})
    return {'source_species_form': list(key), 'evolution_vector_stored': stored, 'routes': routes}


def lineage(rows):
    base, restored = (key_routes(rows, key) for key in (BASE, RESTORED))
    base_keys, restored_keys = ({tuple(route['target_key_as_stored']) for route in source['routes']}
                               for source in (base, restored))
    return {'base': base, 'restored_form': restored, 'exact_666_18_personal_key_exists': EXPECTED in rows,
            'restored_evolution_target_666_18_as_stored': EXPECTED in restored_keys,
            'base_and_restored_stored_target_sets_differ': base_keys != restored_keys,
            'localized_pattern_name_or_runtime_evolution_verified': False}


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 0.85
    target = released_report(TARGET_JOB, TARGET_SHA)
    personal = released_report(PERSONAL_JOB, PERSONAL_REPORT_SHA)
    known = released_report(SNORUNT_JOB, SNORUNT_SHA)
    expected = personal['archive_member']
    require(target['species_form'] == list(RESTORED) and target['native_exact_personal_form_present'] is True
            and target['native_personal_receipt_sha256'] == PERSONAL_REPORT_SHA
            and personal['logical_path'] == PERSONAL and personal['indexed_owner'] == OWNER
            and personal['pack_bytes_inspected'] == PACK_SIZE
            and (expected['decoded_sha256'], expected['decoded_size_declared']) == (MEMBER_SHA, MEMBER_SIZE)
            and known['stock_relationship_control_verified'] is True
            and sha256(bounded_bytes(CONTENT_SOURCE, 32 << 10)).hexdigest() == CONTENT_SHA,
            'compass_spewpa_evolution_authorities_changed')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        archive.read_pack(OWNER, maximum_width=PACK_SIZE)
        member, payload, refusal = read_member(archive, OWNER, fnv(PERSONAL), MEMBER_SIZE)
        require(refusal is None and member == expected and len(payload) == MEMBER_SIZE
                and set(archive.opened) == {OWNER} and archive.total_read == PACK_SIZE,
                'compass_spewpa_exact_native_personal_member_changed')
    reader = _Reader(memoryview(payload), budget)
    rows = key_index(reader.table(at) for at in reader.root.vector(0, MAX_ROWS, required=True))
    stock = level_rule(rows, (361, 0))
    require(len(rows) == personal['numeric_personal_lookup']['complete_unique_key_count'] == 1445
            and all(known.get(key) == value for key, value in stock.items()) and source_stamp(image) == stamp,
            'compass_spewpa_stock_evolution_control_or_input_changed')
    report = lineage(rows)
    budget.check()
    print(json.dumps({'kind': 'za_compass_spewpa_evolution_lineage', 'personal_member_sha256': MEMBER_SHA,
                      'native_target_receipt_sha256': TARGET_SHA, 'snorunt_and_pichu_controls_reproduced': True,
                      **report, 'payload_output_bytes': 0}, allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    def fixture(*target):
        builder = Builder()
        root = builder.table({EVO_SLOT: ('p', 0)} if target else {}, EVO_SLOT + 1)
        if target:
            builder.align(4)
            builder.ref(root, EVO_SLOT, len(builder.data))
            builder.data.extend(pack('<I8H', 1, 12, LEVEL, 0, 0, 0, 0, *target))
        return _Reader(memoryview(builder.finish(root)), _Budget()).root

    rows = {BASE: fixture(666, 0), RESTORED: fixture(*EXPECTED), (666, 0): None, EXPECTED: None}
    report = lineage(rows)
    assert report['restored_evolution_target_666_18_as_stored'] and report['base_and_restored_stored_target_sets_differ']
    assert report['restored_form']['routes'] == [{'method_id': LEVEL, 'level_threshold': 12,
                                                'target_key_as_stored': [666, 18], 'exact_target_personal_key_present': True,
                                                'uninterpreted_arguments_all_zero': True}]
    report = lineage(rows | {RESTORED: fixture()})
    assert report['restored_form']['routes'] == [] and not report['restored_form']['evolution_vector_stored']
    assert not report['restored_evolution_target_666_18_as_stored']
    print('Synthetic exact target-form and absent-evolution-vector checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
