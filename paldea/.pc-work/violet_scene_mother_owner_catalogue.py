"""Join Mother’s exact original identifiers to catalogue names and measured reads."""

from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

from story_avatar_catalog import RESOURCE
from violet_scene_bedroom_mother_template import ACTOR_SHA, UNNUMBERED, VARIANTS, original_trace
from violet_scene_bedroom_owner_probe import DATA, IMAGE, RUN, WINDOW, bounded, source_stamp
from violet_scene_bedroom_render_closure import verify_source_index
from za_native_scene_delivery import contiguous_coverage
from za_native_station_asset_identity import covered_member
from za_native_trace_packs import load_archive_index


TEMPLATE_RECEIPT_SHA = '1954271a88225d735f1efa2623a2a8b3015fe3bd2a8b434f6d12134c8d4b18b0'
MODEL_LABEL, ACTOR_LABEL = 'tr0880_00', 'tr0880_mother'
LABELS = (MODEL_LABEL, ACTOR_LABEL)
TOKEN = {name: re.compile(re.escape(name) + r'(?=$|[._/-]|tr0880_(?:00|mother))') for name in LABELS}
OWNER_LIMIT = 96
ROLE = {'trmdl': 'model', 'trskl': 'skeleton', 'trmsh': 'mesh', 'trmbf': 'mesh_buffer', 'trmtr': 'material',
        'tranm': 'animation', 'tracp': 'animation', 'trsot': 'object_template', 'trins': 'instance',
        'trtbl': 'lookup', 'bfbs': 'schema', 'trscn': 'scene', 'bntx': 'texture'}


def accepted_template():
    raw, _ = bounded(DATA / 'violet-native-bedroom-mother-template-01.json', 128 * 1024)
    if sha256(raw).hexdigest() != TEMPLATE_RECEIPT_SHA:
        raise ValueError('mother_owner_accepted_template_receipt_sha_changed')
    report = json.loads(raw)
    if (report['accepted_actor_receipt_sha256'] != ACTOR_SHA or report['source_unchanged'] is not True
            or report['native_run'] != RUN.name or report['native_completion_verified'] is not True
            or report['selection_status'] != 'one_observed_exact_member' or report['decoded_members'] != 1
            or report['selected_path'] != VARIANTS[1] or report['typed_unnumbered_pointer']['logical_path_candidate'] != UNNUMBERED):
        raise ValueError('mother_owner_accepted_template_source_changed')
    variants = [row for row in report['variants'] if row['logical_path'] == VARIANTS[1]]
    labels = [row for row in report['template']['typed_resource_witnesses'] if row['name'] == MODEL_LABEL
              and row['node_type'] == 'trinity_CharacterCreationMasterComponent' and row['node_ordinal'] == 21]
    if len(variants) != 1 or len(labels) != 1:
        raise ValueError('mother_owner_exact_template_or_model_label_not_unique')
    selected, model = variants[0], labels[0]
    if (model['length_prefixed_type_local_witness'] is not True
            or model['direct_string_slots'] != {'outer': [], 'nested': []}
            or selected['status'] != 'whole_encoded_member_observed' or not selected['complete_original_member_coverage']['baseline_reads']
            or selected['member']['pack'] != selected['decoded_member']['pack']):
        raise ValueError('mother_owner_template_label_or_coverage_changed')
    return report, selected, model


def matching_catalogue(starts, names):
    rows = {}
    for index, owner in enumerate(names):
        if not owner or not owner.startswith('arc/'):
            continue
        spelling = owner.casefold().removesuffix('.trpak')
        labels = [name for name in LABELS if TOKEN[name].search(spelling)]
        if not labels:
            continue
        if len(rows) >= OWNER_LIMIT:
            raise ValueError('mother_owner_exact_token_catalogue_limit')
        match = RESOURCE.search(owner.casefold())
        suffix = match[1] if match else None
        rows[index] = {'owner': owner, 'matched_identifiers': labels, 'suffix': suffix,
                       'role_from_owner_name': ROLE.get(suffix, 'other_named_owner'),
                       'pack_archive_start': starts[index], 'indexed_pack_span': starts[index + 1] - starts[index]}
    return rows


def contained_reads(starts, indexes, reads):
    contained = defaultdict(list)
    for read in reads:
        _, at, stop, _ = read
        index = bisect_right(starts, at) - 1
        if index in indexes and stop <= starts[index + 1]:
            contained[index].append(read)
    return contained


def read_proof(start, width, reads):
    edge = start + width
    coverage = contiguous_coverage((at - start, stop - start) for _, at, stop, _ in reads)
    return {'contained_reads': len(reads), 'prefix_bytes_covered': coverage, 'whole_owner_covered': coverage == width,
            'exact_start_reads': sum(at == start for _, at, _, _ in reads),
            'single_whole_owner_reads': sum((at, stop) == (start, edge) for _, at, stop, _ in reads),
            'first_observer_ms': min((millis for _, _, _, millis in reads), default=None),
            'last_observer_ms': max((millis for _, _, _, millis in reads), default=None)}


def join_trace(starts, names, reads, selected):
    rows = matching_catalogue(starts, names)
    template_owner = selected['member']['pack']
    # The selected template lives in an aggregate owner whose name may omit the actor's labels.
    control_indexes = [index for index, owner in enumerate(names) if owner == template_owner]
    if len(control_indexes) != 1 or len(selected['catalogue_candidates']) != 1:
        raise ValueError('mother_owner_accepted_template_control_owner_not_unique')
    chosen = control_indexes[0]
    retained = contained_reads(starts, rows.keys() | {chosen}, reads)
    start, stop = starts[chosen:chosen + 2]
    interval = (start, stop - start)
    matched = selected['catalogue_candidates'][0]
    witness = selected['complete_original_member_coverage']
    at, width = witness['archive_offset'], witness['encoded_size']
    if (matched['owner'] != template_owner or tuple(matched['indexed_range']) != interval
            or not start <= at < at + width <= stop
            or width != selected['member']['encoded_bytes']
            or covered_member(retained[chosen], at, width) != witness['baseline_reads']):
        raise ValueError('mother_owner_accepted_template_trace_control_changed')
    for index, row in rows.items():
        start, width = row['pack_archive_start'], row['indexed_pack_span']
        source_reads = retained[index]
        row['original_trace'] = read_proof(start, width, source_reads)
        row['coarse_bedroom_entry'] = read_proof(start, width, [read for read in source_reads if WINDOW[0] < read[3] <= WINDOW[1]])
    candidates = sorted(rows.values(), key=lambda row: (not row['coarse_bedroom_entry']['whole_owner_covered'],
                                                        not row['original_trace']['whole_owner_covered'], row['owner']))
    control = {'owner': template_owner, 'indexed_range': interval, 'complete_original_member_coverage': witness}
    return candidates, control


def main():
    template, selected, model = accepted_template()
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, archive_size, _ = load_archive_index(IMAGE)
    reads, trace_sha = original_trace(archive_size)
    if template['original_trace_sha256'] != trace_sha:
        raise ValueError('mother_owner_original_template_trace_digest_changed')
    rows, control = join_trace(starts, names, reads, selected)
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_owner_source_changed_during_catalogue_join')
    supported = [row for row in rows if row['original_trace']['whole_owner_covered']]
    role_counts = dict(Counter(row['role_from_owner_name'] for row in supported))
    report = {'accepted_template_receipt_sha256': TEMPLATE_RECEIPT_SHA,
              'native_run': RUN.name, 'original_trace_sha256': trace_sha, 'native_completion_verified': True,
              'selected_template_path': selected['logical_path'], 'selected_template_owner': selected['member']['pack'],
              'accepted_template_trace_control': control, 'exact_model_label_witness': model,
              'joined_identifiers': LABELS, 'candidate_owners': rows,
              'whole_native_owner_counts_by_name_role': role_counts, 'coarse_bedroom_entry_window_ms': WINDOW,
              'pack_payloads_read': 0, 'member_reference_or_actor_activation_verified': False, 'source_unchanged': True}
    with (DATA / 'violet-native-bedroom-mother-owner-catalogue-01.json').open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    print(json.dumps({'matching_owners': len(rows), 'whole_native_owners': len(supported),
                      'whole_native_owner_counts_by_name_role': role_counts, 'pack_payloads_read': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_owner_catalogue_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
