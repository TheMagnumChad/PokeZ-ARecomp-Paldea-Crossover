"""Recover only the proved read/store operand shape of the exact bedroom camera copy."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import za_native_home_camera_copy_consumer as copy


PREVIOUS_JOB = 'paldea-unified-za-p1-home-camera-copy-consumer-01'
PREVIOUS_SHA = '7fa9e7102379e86cabc841f5bc49f08d73e57d5ea465b5f71edef1b0d8196181'
XYZ_BYTES = 12


def admission():
    report = copy.released_report(PREVIOUS_JOB, PREVIOUS_SHA)
    copy.require(report['sealed_edges_report_sha256'] == copy.PRIOR_SHA
                 and report['stock_main_sha256'] == copy.observe.STOCK_MAIN_SHA
                 and report['word_bounds'] == [copy.PREFIX, copy.SUFFIX]
                 and report['status'] == 'unsupported_exact_copy_operand_shape',
                 'The exact released copy-operand refusal changed')


def transfer_carriers(row):
    cell = copy.cell(row)
    if not cell or cell[2] != 16 or any(any(part) for part in row.get('transforms', ())):
        return None
    operands = row['operands'][:-1]
    if len(operands) == 1 and re.fullmatch(r'q[0-9]+', operands[0][1]):
        return ((copy.lane(operands[0][1]), 16),)
    if len(operands) == 2 and all(re.fullmatch(r'[dx][0-9]+', operand[1]) for operand in operands):
        result = tuple((copy.lane(operand[1]), 8) for operand in operands)
        return result if result[0] != result[1] else None
    return None


def exact_move(row, full_vector_shape):
    op, operands = row['operation'], row['operands']
    if (row['transfer'] or row['writeback'] or len(operands) != 2 or any(part[0] != 'reg' for part in operands)
            or any(any(part) for part in row.get('transforms', ()))):
        return None
    dest, src = (part[1] for part in operands)
    if (op == 'mov' and all(re.fullmatch(r'v[0-9]+', register) for register in (dest, src))
            and row.get('vector_lanes') == [(-1, full_vector_shape)] * 2):
        width = 16
    elif (op == 'mov' and all(re.fullmatch(r'x[0-9]+', register) for register in (dest, src))
          or op == 'fmov' and all(re.fullmatch(r'd[0-9]+', register) for register in (dest, src))):
        width = 8
    else:
        return None
    dest, src = copy.lane(dest), copy.lane(src)
    if {copy.lane(register) for register in row['written']} != {dest}:
        return None
    return (dest, width), (src, width)


def classify(read, middle, store, full_vector_shape):
    source, destination = copy.cell(read), copy.cell(store)
    loaded, stored = transfer_carriers(read), transfer_carriers(store)
    clobbers = {copy.lane(register) for register in middle['written']}
    legacy = {
        'source_plain_16_from_returned_x0_at_zero': source == ('0', 0, 16),
        'destination_plain_16': bool(destination and destination[2] == 16),
        'load_store_roles': read['operation'] in copy.LOAD and store['operation'] in copy.STORE,
        'same_first_transfer_operand': read['operands'][0] == store['operands'][0],
        'first_source_lane_survives': copy.lane(read['operands'][0][1]) not in clobbers,
    }
    types = {None: 'unsupported', 1: 'single_16_byte_carrier', 2: 'ordered_pair_of_8_byte_carriers'}
    result = {'legacy_guard_failures': [name for name, passed in legacy.items() if not passed],
              'source_carrier_form': types[len(loaded) if loaded else None],
              'destination_carrier_form': types[len(stored) if stored else None]}
    if not legacy['load_store_roles'] or not source or source[0] != '0':
        return result | {'status': 'unsupported_source_role'}, None
    if not destination or not loaded or not stored or len(loaded) != len(stored):
        return result | {'status': 'unsupported_or_different_carrier_shape'}, None
    offset = source[1]
    overlap = max(0, min(offset + source[2], XYZ_BYTES) - max(offset, 0))
    result |= {'source_against_known_relative_xyz': ('full' if overlap == XYZ_BYTES else 'partial' if overlap else 'disjoint'),
               'source_start_relation': 'at_returned_address' if offset == 0 else 'after_returned_address' if offset > 0 else 'before_returned_address',
               'known_relative_xyz_overlap_bytes': overlap}
    mapping = dict((carrier, index) for index, carrier in enumerate(loaded) if carrier[0] not in clobbers)
    moved = exact_move(middle, full_vector_shape)
    if moved and moved[1] in loaded:
        mapping[moved[0]] = loaded.index(moved[1])
    if tuple(mapping.get(carrier) for carrier in stored) != tuple(range(len(loaded))):
        return result | {'status': 'unsupported_intermediate_carrier_transfer'}, None
    return result | {'status': 'exact_ordered_16_byte_transfer',
                     'transport': 'unchanged_ordered_carriers' if stored == loaded else 'single_proved_full_width_register_move'}, destination


def project(rows, arm):
    read, middle, store = rows[copy.PREFIX - 3:copy.PREFIX]
    result, destination = classify(read, middle, store, arm.ARM64_VAS_16B)
    if destination is None:
        return result
    base, displacement, width = destination
    return result | {'destination_producer': copy.producer(rows[:copy.PREFIX], base),
                     'first_supported_local_consumer': copy.consumer(rows[copy.PREFIX:], base, displacement, width)}


def self_test():
    def row(op, *operands, writes=(), lanes=()):
        return dict(operation=op, operands=list(operands), writeback=False, transfer=False,
                    vector_lanes=list(lanes), written=set(writes), transforms=[])

    none = row('nop')
    read = row('ldr', ('reg', 'q0'), ('mem', 'x0', None, 4))
    store = row('str', ('reg', 'q0'), ('mem', 'x19', None, 8))
    result, destination = classify(read, none, store, 1)
    assert result['legacy_guard_failures'] == ['source_plain_16_from_returned_x0_at_zero']
    assert result['known_relative_xyz_overlap_bytes'] == 8 and destination == ('19', 8, 16)
    pair = row('ldp', ('reg', 'd0'), ('reg', 'd1'), ('mem', 'x0', None, 0))
    pair_out = row('stp', ('reg', 'd0'), ('reg', 'd1'), ('mem', 'x19', None, 8))
    assert classify(pair, none, pair_out, 1)[0]['status'] == 'exact_ordered_16_byte_transfer'
    assert classify(pair, row('mov', writes=('d1',)), pair_out, 1)[0]['status'] == 'unsupported_intermediate_carrier_transfer'
    swapped = pair_out | {'operands': [*reversed(pair_out['operands'][:2]), pair_out['operands'][2]]}
    assert classify(pair, none, swapped, 1)[1] is None
    move = row('mov', ('reg', 'v1'), ('reg', 'v0'), writes=('v1',), lanes=[(-1, 1), (-1, 1)])
    moved_out = store | {'operands': [('reg', 'q1'), store['operands'][1]]}
    assert classify(read, move, moved_out, 1)[0]['transport'] == 'single_proved_full_width_register_move'
    assert classify(read, move | {'vector_lanes': [(0, 1), (-1, 1)]}, moved_out, 1)[1] is None
    assert classify(read, none, store | {'writeback': True}, 1)[1] is None
    admission()
    copy.admission()
    print('Sealed refusal, displacement, ordered paired transfer, whole register move, clobber and writeback guards checked.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        admission()
        result = copy.probe(project)
        print(json.dumps(result | {'previous_operand_refusal_sha256': PREVIOUS_SHA}, allow_nan=False), flush=True)
