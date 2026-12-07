"""Compare only the two singleton wild parameter member envelopes in a sealed stock read group."""

from hashlib import sha256
import json
import sys
from time import monotonic

from violet_scene_dependencies import Archive, _Budget, fnv
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_fletchling_parameter_delivery import CONTROLS_BY_RUN, LOCK, THROW, delivery, matching_model_group
from za_native_hotel_saved_pose_compare import released_report
from za_native_lechonk_catalogue import CONTROLS, STOCK_WILD, model_folder
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, load_archive_index
from za_native_wild_entry_member import MAX_DECODED, ROOT_SHAPE, accepted_envelope, identity, slot_zero_shape
from za_native_wild_entry_trace import ENTRY


DELIVERY_JOB = 'paldea-unified-za-stock-fletchling-parameter-delivery-02'
DELIVERY_SHA = 'aa197c5abe408731895873c8bfce4004dcc4ef58929e06ca9888b6be958cddf4'
SLOT_JOB = 'paldea-unified-za-stock-wild-entry-member-slot-zero-01'
SLOT_SHA = '3c9330cd3de7862c1ed1b43b6a953cfc3b1555f7744683dec4b42c52c47babc0'
TARGET = STOCK_WILD.replace('0677', '0661')
OWNER_LIMIT = 1024
PAIR_JOB = 'paldea-unified-za-stock-wild-parameter-shape-pair-01'
PAIR_SHA = 'bcd6720534ed121265657bfbb6875fe062b836f3c52e01709ab781315197bd1c'
WIRE_JOB = 'paldea-unified-za-stock-wild-parameter-wire-01'
WIRE_SHA = '3064cfc60dc7e42bc0de46153a67c01c08878ab1a365c9ad8fb0c90f0463c9a1'


def require_group(prior):
    group = prior['identical_four_request_group_both_runs']
    model = prior['paths']['stock_fletchling_model']
    owners = tuple(row['whole_named_owner'] for row in group)
    if (prior['kind'] != 'za_stock_fletchling_parameter_delivery' or prior['pack_payloads_opened'] != 0
            or prior['live_spawn_or_placement_owner_verified'] is not False
            or tuple(row['ordinal'] for row in group) != (1568, 1569, 1570, 1571)
            or len(set(owners)) != 4 or any(not isinstance(name, str) for name in owners)
            or tuple(owners[i] for i in (0, 2, 3)) != (STOCK_WILD, TARGET, model['exact_owner'])
            or not owners[1].startswith('arc/ik_pokemondatapm0733pm0733_00_00')
            or model['logical_path'] != model_folder('0753') + '.trmdl'
            or not owners[3].startswith('arc/ik_pokemondatapm0753pm0753_00_00')
            or prior['exact_pack_name_checks']['0661']['present_by_exact_pack_name'] is not True):
        raise ValueError('The sealed pair and exact two-stock-actor read group changed')
    return group, owners


def trace_spans(prior, group, owners, runs, starts, names, size):
    spans = {}
    for name in owners:
        i, = (i for i, candidate in enumerate(names) if name == candidate)
        spans[name] = (starts[i], starts[i + 1] - starts[i])
    if (spans[STOCK_WILD] != CONTROLS[STOCK_WILD][1:3]
            or any(not 0 < spans[owner][1] <= OWNER_LIMIT for owner in (STOCK_WILD, TARGET))):
        raise ValueError('An exact parameter owner changed span or exceeded its bound')
    exact = (prior['known_0677_owner_reads'], prior['exact_pack_name_checks']['0661']['observed_reads'])
    for run, (_, trace, cuts) in runs.items():
        reads = archive_ranges(trace)
        if any(not 0 <= lo < hi <= size for _, lo, hi, _ in reads):
            raise ValueError('An exact retained trace exceeds the indexed archive')
        if matching_model_group(reads, spans, spans[STOCK_WILD], spans[owners[3]]) != group:
            raise ValueError('The known four whole requests did not repeat in the admitted trace')
        for owner, ordinal, witnessed in zip((STOCK_WILD, TARGET), (1568, 1570), exact, strict=True):
            observed = delivery(reads, spans[owner], cuts)
            if (observed['whole_request_ordinals'] != [ordinal] or json.loads(json.dumps(observed)) != witnessed[run]):
                raise ValueError('An exact singleton owner whole-read witness did not reproduce')
    return {owner: spans[owner] for owner in (STOCK_WILD, TARGET)}


def decode_singleton(archive, owner, span, *, expected=None):
    if archive.packs.get(fnv(owner)) != span:
        raise ValueError('The physical singleton parameter owner changed')
    _, _, members = archive.read_pack(owner, maximum_width=span[1])
    if len(members) != 1:
        raise ValueError('Expected exactly one physical parameter member')
    key, = members
    row, _ = archive.member(owner, key, decode=False)
    if (row is None or (row['pack'], row['member_hash']) != (owner, f'{key:016x}')
            or row['encoding'] not in ('stored', 'oodle') or not 0 < row['encoded_bytes'] < span[1]
            or not 0 < row['decoded_size_declared'] <= MAX_DECODED
            or expected is not None and (row['member_hash'], row['decoded_size_declared']) !=
            (expected['member_key'], expected['decoded_bytes'])):
        raise ValueError('The exact singleton row, decoded size or codec is outside scope')
    decoded, payload = archive.member(owner, key, decode=True)
    if (payload is None or len(payload) != row['decoded_size_declared']
            or decoded != dict(row, decoded_sha256=sha256(payload).hexdigest())):
        raise ValueError('The singleton decode did not reproduce its declared identity')
    return payload, {'owner': owner, 'decoded_bytes': len(payload), 'sha256': decoded['decoded_sha256']}


def compare_shape(payloads, budget, accepted, accepted_slot):
    roots = [identity(payload, budget) for payload in payloads]
    if roots[0] != accepted['identity']:
        raise ValueError('The original 0677 structural witness did not reproduce')
    shapes, options = [], []
    for index, (payload, root) in enumerate(zip(payloads, roots, strict=True)):
        alternatives = {}
        shape = {'classification': 'outside_prior_root_shape'}
        if root == ROOT_SHAPE:
            try:
                shape = slot_zero_shape(payload, budget, expected_bytes=len(payload), keep_options=alternatives.update)
            except ValueError:
                if index == 0:
                    raise
                budget.check()
                shape = {'classification': 'outside_prior_root_storage_shape'}
        shapes.append(shape)
        options.append(alternatives)
    if shapes[0] != accepted_slot['slot_zero']:
        raise ValueError('The original sealed 0677 slot-zero ambiguity did not reproduce')
    shared = sorted(label for label in options[0].keys() & options[1].keys() if options[0][label] == options[1][label])
    return {'root_envelopes': roots, 'same_root_envelope': roots[0] == roots[1],
            'slot_zero_statuses': [shape['classification'] for shape in shapes],
            'slot_zero_matching_structural_options': [
                {'candidate_shape': label, 'child_table_count': len(options[0][label]),
                 'first_child_shape_metadata': options[0][label][:4]} for label in shared],
            'unique_interpretation_verified': False,
            'independent_schema_verified': False, 'placement_or_species_field_semantics_verified': False}


def main(*, wire_shape=False, slot2=False):
    expected_wire = released_report(WIRE_JOB, WIRE_SHA) if slot2 else None
    wire_shape = wire_shape or slot2
    expected_pair = released_report(PAIR_JOB, PAIR_SHA) if wire_shape else None
    prior = released_report(DELIVERY_JOB, DELIVERY_SHA)
    group, owners = require_group(prior)
    accepted = accepted_envelope()
    accepted_slot = released_report(SLOT_JOB, SLOT_SHA)
    if (any(accepted_slot[key] != value for key, value in accepted.items())
            or accepted_slot['slot_zero'] != {'classification': 'ambiguous_target_shape_withheld'}
            or accepted_slot['resource_schema_verified'] is not False):
        raise ValueError('Expected the original protected 0677 ambiguous shape report')
    runs = {run: history(run, pin, authored_prefix='unified-za-') for run, pin in CONTROLS_BY_RUN.items()}
    hold, throw = (runs[run][0] for run in (LOCK, THROW))
    if ({hold['qa_save_seed'], throw['qa_save_seed']} != {ENTRY} or throw['input'] != hold['input'] + ',3478:ZR:24'):
        raise ValueError('Expected the exact independent aim and throw traces from the same stock checkpoint')
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the current sealed offline sources')
    image = INPUT / 'za/romfs.bin'
    before, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 14
    starts, names, size, _ = load_archive_index(image)
    spans = trace_spans(prior, group, owners, runs, starts, names, size)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        old, first = decode_singleton(archive, STOCK_WILD, spans[STOCK_WILD], expected=accepted)
        new, second = decode_singleton(archive, TARGET, spans[TARGET])
        if set(archive.opened) != {STOCK_WILD, TARGET} or archive.total_read != sum(width for _, width in spans.values()):
            raise ValueError('Expected only the two exact whole parameter owners')
    result = compare_shape((old, new), budget, accepted, accepted_slot)
    if source_stamp(image) != before:
        raise ValueError('The stock archive changed during the read-only check')
    report = {'prior_two_trace_delivery_sha256': DELIVERY_SHA, 'prior_0677_shape_sha256': SLOT_SHA,
              'whole_owner_bytes_read': sum(width for _, width in spans.values()), 'members': [first, second],
              'shape_comparison': result, 'native_spawn_receiver_verified': False}
    if wire_shape:
        from za_native_wild_parameter_wire import compare_wire, require_exact_pair

        require_exact_pair(expected_pair, report)
        known_model = prior['paths']['stock_fletchling_model']['logical_path'].encode('ascii')
        slot2_tables = []
        keep = slot2_tables.append if slot2 else None
        report = {'prior_pair_report_sha256': PAIR_SHA, 'members': report['members'], 'only_two_singletons_decoded': True,
                  'wire_comparison': compare_wire((old, new), budget, known_model, keep_slot2=keep),
                  'native_spawn_receiver_verified': False}
    if slot2:
        from za_native_wild_parameter_slot2 import compare_slot2, require_wire_report, resource_witnesses

        require_wire_report(expected_wire, json.loads(json.dumps(report)), PAIR_SHA)
        known = resource_witnesses(released_report, prior, known_model)
        report = {'prior_pair_report_sha256': PAIR_SHA, 'prior_wire_report_sha256': WIRE_SHA, 'members': report['members'],
                  'slot2_reference_check': compare_slot2(slot2_tables, known), 'native_spawn_receiver_verified': False}
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--wire-shape'], ['--slot2-resource']):
        raise SystemExit('Expected no arguments, --wire-shape, or --slot2-resource')
    main(wire_shape=sys.argv[1:] == ['--wire-shape'], slot2=sys.argv[1:] == ['--slot2-resource'])
