"""Name the immediate native reads around the stock-only zone template reload."""

from bisect import bisect_left
from hashlib import sha256
import json

from za_native_fletchling_parameter_delivery import CONTROLS_BY_RUN
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import load_intervals, trace_rows, trace_path
from za_poco_spawner_owner_profile import QA, bounded_bytes, readback
from za_poco_stock_zone_template_lookup import IMAGE, released_report


LOOKUP_JOB = 'paldea-za-poco-stock-zone-template-lookup-01'
LOOKUP_SHA = 'be7a23aac6c5a608d2370e039dc0391e05bc715533373dfa6c8bc6dc360dc428'
LINK_RUNS = {
    'poco-area-outdoor-zone-link-01': '898614c9b818961cc2417cba6f018e696ed78fa0e196e9426b7b114fa6225318',
    'poco-area-outdoor-zone-link-02': '0862b91b5d271f8889ebcf7102b0e823c1f7c098559ebd7bfb41986018401229',
}
RADIUS = 12


def linked_history(label, pin):
    run = QA / label
    raw = bounded_bytes(run / 'receipt.json', 64 << 10)
    if sha256(raw).hexdigest() != pin:
        raise ValueError('The exact linked Poco receipt changed')
    native = json.loads(raw)
    log = bounded_bytes(run / 'game.log', 16 << 20).decode('utf-8', 'replace').replace('\\', '/').casefold()
    proof = readback(run, log, native)
    if (not proof['observer_complete'] or not proof['stock_zone_collider_owner_read']
            or proof['stock_owner_observed'] or proof['stock_pass_observed']):
        raise ValueError('Expected the verified collider-loading, scheduler-inactive Poco run')
    trace = trace_path(run / 'romfs-reads.log')
    body = bounded_bytes(trace, 24 << 20)
    if sha256(body).hexdigest() != native['poco_terrain_reload']['native_spawn_table_delivery']['trace_sha256']:
        raise ValueError('The exact linked Poco trace changed')
    with trace.open('rb') as stream:
        return archive_ranges(list(trace_rows(stream)))


def nearby_reads(rows, anchor):
    return {(start, stop): (ordinal, ms) for ordinal, start, stop, ms in rows if abs(ordinal - anchor) <= RADIUS}


def match_owners(starts, names, ranges):
    result = {}
    for start, end in ranges:
        slot = bisect_left(starts, start)
        if slot < len(names) and starts[slot] == start and starts[slot + 1] == end and names[slot] is not None:
            result[start, end] = names[slot]
    return result


def probe():
    lookup = released_report(LOOKUP_JOB, LOOKUP_SHA)
    base, template = lookup['templates']
    start, width = template['archive_owner_span']
    coverage = template['archive_owner_coverage']
    if base['status'] != 'exact_original_path_missing' or template['status'] != 'exact_archive_member_span_checked':
        raise ValueError('Expected the exact numbered stock template lookup')
    windows = {}
    for run, pin in CONTROLS_BY_RUN.items():
        rows = archive_ranges(history(run, pin, authored_prefix='unified-za-')[1])
        first, latest = coverage[run]['whole_exact_request_ordinals_and_ms']
        if first[0] != 622 or latest[0] != 1574:
            raise ValueError('Unexpected first and later stock template requests')
        windows[run] = nearby_reads(rows, latest[0])
        if windows[run].get((start, start + width)) != tuple(latest):
            raise ValueError('Expected the exact second whole stock template owner read')
    linked = {run: linked_history(run, pin) for run, pin in LINK_RUNS.items()}
    links_full = {run: {(start, end) for _, start, end, _ in rows} for run, rows in linked.items()}
    common = set.intersection(*(set(rows) for rows in windows.values()))
    starts, names, _ = load_intervals(IMAGE)
    indexed = match_owners(starts, names, common)
    order = next(iter(windows.values()))
    return {'kind': 'za_stock_wild_zone_reload_named_neighbors', 'lookup_receipt_sha256': LOOKUP_SHA,
            'stock_neighborhoods': len(windows), 'trace_ordinal_radius': RADIUS,
            'exact_shared_stock_owners': [{'owner': name, 'bytes': end - start,
                                          'stock_rows': {run: rows[start, end][0] for run, rows in windows.items()},
                                          'exact_whole_reads_in_linked_poco': {run: (start, end) in ranges
                                                                               for run, ranges in links_full.items()}}
                                         for (start, end), name in sorted(indexed.items(), key=lambda entry: order[entry[0]])],
            'pack_payloads_opened': 0, 'specific_native_activation_owner_verified': False}


if __name__ == '__main__':
    print(json.dumps(probe()), flush=True)
