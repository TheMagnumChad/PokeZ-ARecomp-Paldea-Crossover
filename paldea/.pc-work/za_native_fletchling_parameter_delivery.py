"""Join only the known Fletchling identifiers to the exact stock lock and catch traces."""

from argparse import ArgumentParser
from itertools import product
import json

from violet_scene_dependencies import _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_lechonk_catalogue import CONTROLS, STOCK_WILD, model_folder, verify_stock_reads
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, load_archive_index
from za_native_wild_entry_member import MEMBER_KEY, accepted_envelope
from za_native_wild_entry_trace import ENTRY, read_history
from za_native_wild_zone_data_fingerprint import prerequisites


LOCK = 'stock-wild-field-lock-01'
THROW = 'stock-wild-throw-01'
CONTROLS_BY_RUN = {
    LOCK: ('b2d77f27e91f2be036dc943d63cfba992cb3a97240f4964d6413f59fa4738318',
           'f4e49fad3814628fafe39b1c4d0aa70fcd78d3f119ffbc216810275b318c374c',
           '1acc6dd7fe1a386cc941d6db36ecc47012e1a9868c36e2ddb3e6de8db9f2f05b', 1739,
           {3470: 'd2db2529f7a69708b170e061ff21d875f580e6d7476eb8d9c3562302a49b15d7'}),
    THROW: ('8ddd7d3b9d1a7d5c602520927e8177b9cf062b22d9e88e127e1359bbb5e9e5bc',
            '64981db97cc65cf8fcf927bf868ccfd84482799b221560f2030db4d3aadc7fd5',
            'ccd0878e67f9095ebef39496cd2df807a393a207032506646244db72fcf5c7ed', 1743,
            {3540: '8729a1b45b28873f28fc95cd4d8814c680078ba9e5501684d36f2edbc53f1441',
             3780: '3b3969134ffbbe9a7171c0deca0fe5d11f37da94b45425a1e109491a222e65d4'}),
}


def spelling_witness():
    # Try only separator positions shared by the stock flattened owner and existing path convention.
    pieces = ('param_chrdata', 'character', 'pokemon', 'wild_single', '0677_00_00.bin')
    choices = (''.join(a + b for a, b in zip(pieces[:-1], separators, strict=True)) + pieces[-1]
               for separators in product(('', '/'), repeat=4))
    candidates = [path for path in choices if fnv(path) == MEMBER_KEY]
    if len(candidates) > 1:
        raise ValueError('The admitted stock singleton path spelling is ambiguous')
    return next(iter(candidates), None)


def delivery(reads, span, cuts):
    start, width = span
    end = start + width
    return {'whole_request_ordinals': [i for i, lo, hi, _ in reads if (lo, hi) == (start, end)],
            'any_overlap_count': sum(lo < end and start < hi for _, lo, hi, _ in reads),
            'whole_reads_before_reviewed_capture': {frame: sum((lo, hi) == (start, end) and ms < cut
                for _, lo, hi, ms in reads) for frame, cut in cuts.items()}}


def matching_model_group(reads, intervals, parameter_span, model_span):
    # The reviewed replays each read the exact model three archive requests after the 0677 owner.
    parameter = delivery(reads, parameter_span, {})['whole_request_ordinals']
    model = delivery(reads, model_span, {})['whole_request_ordinals']
    if len(parameter) != 1 or len(model) != 1 or model[0] - parameter[0] != 3:
        raise ValueError('The exact four-request model group changed')
    window = [row for row in reads if parameter[0] <= row[0] <= model[0]]
    if len(window) != 4:
        raise ValueError('A read in the exact four-request model group is not a whole archive request')
    by_range = {span: name for name, span in intervals.items()}
    return [{'ordinal': i, 'whole_named_owner': by_range.get((start, end - start))}
            for i, start, end, _ in window]


def main(include_group=False):
    model_code = f'{prerequisites()[3]:04d}'
    accepted_envelope()
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the verified private offline game inputs')
    stock = {run: history(run, pins, authored_prefix='unified-za-') for run, pins in CONTROLS_BY_RUN.items()}
    lock, throw = (stock[run][0] for run in (LOCK, THROW))
    if ({lock['qa_save_seed'], throw['qa_save_seed']} != {ENTRY} or throw['input'] != lock['input'] + ',3478:ZR:24'):
        raise ValueError('Expected the exact stock seed and native throw added to the aim-only control')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    intervals = {name: (start, stop - start) for name, start, stop in zip(names, starts, starts[1:]) if name}
    verify_stock_reads(intervals, read_history(ENTRY)[1])
    queries = {'stock_fletchling_model': model_folder(model_code) + '.trmdl'}
    spelling = spelling_witness()
    if spelling is not None:
        queries |= {'stock_parameter_0677': spelling, 'fletchling_personal_number': spelling.replace('0677', '0661'),
                    'fletchling_model_number': spelling.replace('0677', model_code)}
    keys = {label: fnv(path) for label, path in queries.items()}
    catalogue = archive_members(image, before[0], keys.values(), _Budget())
    if (len(set(keys.values())) != len(keys)
            or spelling is not None and catalogue[MEMBER_KEY] != [STOCK_WILD]):
        raise ValueError('The exact stock singleton catalogue control changed')
    reads = {run: (archive_ranges(rows), cuts) for run, (_, rows, cuts) in stock.items()}
    if any(hi > size for rows, _ in reads.values() for _, _, hi, _ in rows):
        raise ValueError('A retained stock request exceeds the original archive')
    results = {}
    for label, key in keys.items():
        owners = catalogue[key]
        if len(owners) > 1:
            raise ValueError('One exact asked-for resource has ambiguous owners')
        owner = next(iter(owners), None)
        if owner is not None and owner not in intervals:
            raise ValueError('A named owner does not match the exact pack index')
        results[label] = {'logical_path': queries[label], 'exact_owner': owner,
                          'observed_reads': {run: delivery(rows, intervals[owner], cuts)
                                             for run, (rows, cuts) in reads.items()} if owner else {}}
    stock_span = CONTROLS[STOCK_WILD][1:3]
    result = {'kind': 'za_stock_fletchling_parameter_delivery', 'rooted_stock_parameter_path': spelling is not None,
              'known_0677_owner_reads': {run: delivery(rows, stock_span, cuts) for run, (rows, cuts) in reads.items()}}
    if include_group:
        model_owner = results['stock_fletchling_model']['exact_owner']
        if model_owner is None:
            raise ValueError('The independently observed native Fletchling model has no exact catalogue owner')
        groups = {run: matching_model_group(rows, intervals, stock_span, intervals[model_owner])
                  for run, (rows, _) in reads.items()}
        if groups[LOCK] != groups[THROW]:
            raise ValueError('The same pre-throw model group does not repeat in both stock controls')
        exact_pack_candidates = {}
        for digits in ('0661', model_code):
            name = STOCK_WILD.replace('0677', digits)
            exact_pack_candidates[digits] = {'present_by_exact_pack_name': name in intervals,
                                             'observed_reads': {run: delivery(rows, intervals[name], cuts)
                                                                for run, (rows, cuts) in reads.items()}
                                             if name in intervals else {}}
        result.update(identical_four_request_group_both_runs=groups[LOCK], exact_pack_name_checks=exact_pack_candidates)
    result.update(paths=results, clock_basis='coarse trace start to capture write', pack_payloads_opened=0,
                  live_spawn_or_placement_owner_verified=False)
    if source_stamp(image) != before:
        raise ValueError('The private source ROMFS changed during the directory-only check')
    print(json.dumps(result, allow_nan=False), flush=True)


def self_test():
    rows = [(1, 10, 20, 5), (2, 12, 18, 6), (3, 0, 10, 7), (4, 10, 20, 8)]
    assert delivery(rows, (10, 10), {100: 8, 200: 9}) == {
        'whole_request_ordinals': [1, 4], 'any_overlap_count': 3,
        'whole_reads_before_reviewed_capture': {100: 1, 200: 2}}
    assert delivery(rows, (21, 1), {})['any_overlap_count'] == 0
    group = [(1, 10, 20, 5), (2, 12, 18, 6), (3, 40, 42, 7), (4, 50, 60, 8)]
    assert matching_model_group(group, {'first': (10, 10), 'third': (40, 2), 'last': (50, 10)},
                                (10, 10), (50, 10)) == [
        {'ordinal': i, 'whole_named_owner': name} for i, name in enumerate(('first', None, 'third', 'last'), 1)]
    print('Synthetic whole, partial, touching and capture-cut controls passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--self-test', action='store_true')
    modes.add_argument('--group', action='store_true')
    args = parser.parse_args()
    self_test() if args.self_test else main(args.group)
