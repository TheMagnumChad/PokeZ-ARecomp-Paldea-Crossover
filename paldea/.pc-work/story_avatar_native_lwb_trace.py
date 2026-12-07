"""Bind one named Z-A LWB interval to the retained stock city replay."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json

from story_avatar_shared_trace import RUNS as STATION_RUNS
from story_avatar_uniform_trace import bounded, pinned
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, load_archive_index, trace_rows


PACK = 'arc/ik_charamodel_pcp2_lwb0001_00_widep2_lwb0001_00.trmdl.trpak'
RUN = 'za-ftw-stock-03'
RUN_SHA = '1df24b50540482101b8e328ed1842150a12b8f3e24cd814f91511650f2680aa4'
TRACE_SHA = '96c08b5230f58cfbb1a8c1d262b72cecd7c7f6787667ffea64b509a991f67275'
CATALOG_SHA = 'f702c20be27a627c32f88da046622522099c17dc3d8af837cea86a125866b54f'
SHARED_SHA = '51be91af8d2f5df531ad60495e62220e044892f120078286eb10473bbaa2c8cf'
HELD = ((1443, 1324663104, 4352, 19731), (1444, 4711732016, 1069872, 19731))


def inspect_interval(start, stop, held):
    if stop <= start:
        raise ValueError('Invalid named LWB interval')
    exact = [row for row in held if row[1] == start and row[1] + row[2] == stop]
    overlapping = [row for row in held if row[1] < stop and start < row[1] + row[2]]
    return {'directory_interval': [start, stop], 'indexed_pack_bytes': stop - start,
            'exact_stock_whole_pack_read': exact[0] if len(exact) == 1 else None,
            'held_stock_intersecting_reads': overlapping,
            'status': 'one_exact_complete_named_pack_read' if len(exact) == 1 else 'named_pack_full_range_unverified'}


def admitted_stock_reads():
    catalogue = pinned(INPUT / 'story-avatar-asset-catalog-02.json', CATALOG_SHA)
    shared = pinned(INPUT / 'story-avatar-shared-trace-02.json', SHARED_SHA)
    candidate, = [row for row in catalogue['titles']['za']['pc_wardrobe_prefix']['sample'] if row['pack'] == PACK]
    matching = [row for row in shared['shared_candidate_samples']['pc_part'] if row['part_code'] == 'lwb']
    if (shared['trace_runs'] != list(STATION_RUNS) or shared['pack_payloads_read'] != 0
            or (candidate['kind'], candidate['opening_exact_start_reads'], candidate['opening_first_ms']) != ('trmdl', 3, 3338)
            or shared['shared_pc_part_counts_by_kind']['lwb'] != {'trmdl': 1}
            or [(row['pack'], row['opening_exact_start_reads'], row['reload_exact_start_reads'])
                for row in matching] != [(PACK, 3, 1)]):
        raise ValueError('Expected one retained named lower-body pack candidate')
    root = PRIVATE / 'unified-za-qa' / RUN
    receipt = pinned(root / 'receipt.json', RUN_SHA)
    raw, _ = bounded(root / 'romfs-reads.log', 256 * 1024)
    if (sha256(raw).hexdigest() != TRACE_SHA or receipt['exit_code'] != 0
            or not all(receipt[key] for key in ('seeded_qa_save', 'source_romfs_unchanged', 'game_render_series_complete'))
            or receipt['global_input_or_desktop_switch'] is not False):
        raise ValueError('Expected exact complete stock city run and trace')
    positions = {row[0] for row in HELD}
    rows = tuple((i, start, width, when) for i, (subject, start, width, when) in
                 enumerate(trace_rows(BytesIO(raw)), 1) if i in positions and subject == PACK_ARCHIVE.encode())
    if rows != HELD:
        raise ValueError('The two retained stock candidate intervals changed')
    return rows


def main():
    rows = admitted_stock_reads()
    source = INPUT / 'za/romfs.bin'
    if source.resolve(strict=True) != source:
        raise ValueError('Expected direct staged Z-A resource image')
    starts, names, total, _ = load_archive_index(source)
    index, = [i for i, name in enumerate(names) if name == PACK]
    if any(start + count > total for _, start, count, _ in rows):
        raise ValueError('Retained stock ranges exceed the staged archive extent')
    result = inspect_interval(starts[index], starts[index + 1], rows)
    print(json.dumps({'kind': 'za_stock_city_named_lwb_pack_discrimination', 'run': RUN, 'trace_sha256': TRACE_SHA,
                      'pack': PACK, 'read_row_fields': ['ordinal', 'archive_offset', 'read_bytes', 'millis'],
                      **result, 'decoded_members': 0, 'other_retained_shared_lwb_model_candidates': [],
                      'active_body_model_or_material_verified': False}, separators=(',', ':')), flush=True)


def self_test():
    row, = HELD[1:]
    n, start, span, when = row
    assert inspect_interval(start, start + span, HELD)['exact_stock_whole_pack_read'] == row
    assert inspect_interval(start, start + span + 1, HELD)['exact_stock_whole_pack_read'] is None
    assert inspect_interval(start + 1, start + span, HELD)['held_stock_intersecting_reads'] == [row]
    print('Stock LWB interval discrimination synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
