"""Verify one Violet uniform material and the exact retained native cuff row."""

from hashlib import sha256
import json
from pathlib import PurePosixPath
from time import monotonic

from story_avatar_footwear_closure import material_description, owner_edges
from story_avatar_native_leg_visibility_probe import FIT_RUN, FIT_SHA
from story_avatar_uniform_bottoms_pilot import LEG_RUN, LEG_SHA
from story_avatar_uniform_model_probe import PACK_BYTES, checked_pack_reads
from story_avatar_uniform_skin_order import PALETTE_RUN, PALETTE_SHA
from story_avatar_uniform_skin_probe import MESH, MODEL_RECEIPT_SHA, PACK, TRACE_RUN, TRACE_SHA, checked_model, covered_decode
from story_avatar_uniform_tops_pilot import TOP_RUN, TOP_SHA
from story_avatar_uniform_trace import IMAGE, RUNS, bounded, pinned, retained_trace
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_trace_packs import PRIVATE


MATERIAL = str(PurePosixPath(MESH).with_suffix('.trmtr'))
KEY = 0x597FA3CCE6245EE1
MATERIAL_LIMIT = 64 * 1024


def admission():
    model = checked_model()
    exact = [r for r in model['exact_reference_owners'] if r['logical_path'] == MATERIAL]
    expected = {'literal': PurePosixPath(MATERIAL).name, 'evidence': 'length_prefixed_descriptor_string',
                'root_string_slots': [], 'logical_path': MATERIAL, 'owner_pack': PACK, 'member_hash': f'{KEY:016x}'}
    if fnv(MATERIAL) != KEY or exact != [expected]:
        raise ValueError('Expected the exact model material link already present in the retained Violet trace')
    palette = pinned(PRIVATE / 'runs' / PALETTE_RUN / 'child.log', PALETTE_SHA)
    parts = {r[2] for mesh in palette['diagnostic']['mesh_rows'] for r in mesh['accounted_part_ranges']}
    if parts != {'tops02', 'tops02_skin', 'bottoms02'}:
        raise ValueError('Expected the three verified original Violet part labels')
    fit = pinned(PRIVATE / 'runs' / TOP_RUN / 'child.log', TOP_SHA)
    if fit['native_upper']['material']['materials'] != [
            {'name': name, 'shader_label_strings': ['IkCharacter']} for name in ('upperbody_skin', 'tops')]:
        raise ValueError('Expected the exact retained stock material control')
    return parts, fit['native_upper']['material']['materials']


def cuff_witness():
    fit = pinned(PRIVATE / 'runs' / FIT_RUN / 'child.log', FIT_SHA)['extent_comparison']
    legs = pinned(PRIVATE / 'runs' / LEG_RUN / 'child.log', LEG_SHA)['diagnostic']
    belt, cuff, _ = fit['stock_targets']
    lo, hi = cuff['stock_extent_xyz'][1]
    calf_floor, short_hem = legs['exposure_bands']['calf_y']
    if (belt['stock_mesh_name'], cuff['stock_mesh_name']) != ('lwb_belt_mesh_shape', 'lwb_pantshole_mesh_shape') or not (
            legs['barefeet_mesh_spans_both_calves'] is True and calf_floor < lo < hi < short_hem == fit['donor_extent_xyz'][1][0]
            and not any(legs['missing_non_degenerate_triangle_y_ranges']['calf_y'].values())):
        raise ValueError('Retained cuff/body coverage discriminator changed')
    return {'stock_lwb_mesh_row_ordinal': 1, 'mesh_name': cuff['stock_mesh_name'], 'cuff_y_range': (lo, hi),
            'donor_shorts_hem_gap': short_hem - hi, 'stock_body_calf_y_range': (calf_floor, short_hem),
            'stock_belt_is_separate_ordinal': 0, 'live_cuff_visibility_or_radial_skin_coverage_verified': False}


def read_violet_material(budget):
    prior = pinned(PRIVATE / 'runs' / TRACE_RUN / 'child.log', TRACE_SHA)
    traces = {label: retained_trace(label, digests) for label, digests in RUNS.items()}
    index_raw, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if {value[2] for value in traces.values()} != {sha256(index_raw).hexdigest()}:
        raise ValueError('Retained uniform traces no longer match the staged Violet index')
    before = source_stamp(IMAGE)
    if archive_members(IMAGE, before[0], {KEY}, budget) != {KEY: [PACK]}:
        raise ValueError('Expected one exact archived Violet material owner')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        reads = checked_pack_reads(prior, PACK, archive.packs[fnv(PACK)], traces)
        archive.read_pack(PACK, maximum_width=PACK_BYTES[PACK])
        member, payload = covered_decode(archive, MATERIAL, KEY, MATERIAL_LIMIT, reads)
        if set(archive.opened) != {PACK} or archive.total_read != PACK_BYTES[PACK]:
            raise ValueError('Material probe accessed an unrelated pack')
    if source_stamp(IMAGE) != before:
        raise ValueError('Violet material source changed during the read-only check')
    return before, member, payload


def main():
    expected_parts, stock = admission()
    cuffs = cuff_witness()
    budget = _Budget()
    budget.deadline = monotonic() + 15
    before, member, payload = read_violet_material(budget)
    description, queries = material_description(payload, MATERIAL, budget)
    links = owner_edges(IMAGE, before[0], queries, budget)
    if source_stamp(IMAGE) != before:
        raise ValueError('Violet material source changed during the read-only check')
    by_name = {row['name']: row['shader_label_strings'] for row in description['materials']}
    report = {'kind': 'violet_uniform_original_material_and_stock_cuff_localization', 'model_receipt_sha256': MODEL_RECEIPT_SHA,
              'violet': member | description, 'expected_violet_native_mesh_part_names': sorted(expected_parts),
              'all_original_part_names_uniquely_bound': len(by_name) == len(description['materials'])
              and expected_parts <= by_name.keys(), 'stock_upper_material_control': stock,
              'texture_directory_links': links, 'cuff_geometry_metadata': cuffs, 'material_descriptors_decoded': 1,
              'texture_payloads_decoded': 0, 'shader_runtime_compatibility_verified': False, 'payloads_written': 0}
    result = json.dumps(report, allow_nan=False, separators=(',', ':'))
    if len(result.encode('utf-8')) > 32 * 1024:
        raise ValueError('Uniform material report exceeded metadata scope')
    print(result, flush=True)


if __name__ == '__main__':
    main()
