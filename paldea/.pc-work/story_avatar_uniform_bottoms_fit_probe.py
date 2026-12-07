"""Measure one verified donor bottoms row against the exact stock pants target."""

from argparse import ArgumentParser
import json
from math import isfinite

from story_avatar_native_lwb_body_probe import DESTINATION_RUN, DESTINATION_SHA, PACK, body_rows
from story_avatar_uniform_skin_order import PALETTE_RUN, PALETTE_SHA, ROWS
from story_avatar_uniform_skin_probe import BUFFER_LEAF, audit_exact_pair
from story_avatar_uniform_trace import pinned
from za_native_trace_packs import PRIVATE


STOCK_RUN = 'paldea-story-avatar-za-stock-lwb-body-probe-01'
STOCK_SHA = '4132645797a487435c69fd2739e828ffa7673533941f8a275bc1e5b41ee03c1a'
STOCK_ROWS = (('lwb_belt_mesh_shape', 432), ('lwb_pantshole_mesh_shape', 56), ('lwb_pants_mesh_shape', 976))
PART_NAME = 'bottoms'
VIOLET_PART_NAME = 'bottoms02'
EXPECTED_MAP = {2: 1, 3: 2, 60: 62, 62: 63, 67: 69}


def admitted_fit_inputs():
    stock = pinned(PRIVATE / 'runs' / STOCK_RUN / 'child.log', STOCK_SHA)
    material = stock['material']['materials']
    targets = stock['primary_mesh_rows']
    if (stock['kind'] != 'za_stock_lwb_primary_mesh_and_material_proof' or stock['pack'] != PACK
            or stock['decoded_members'] != 4 or stock['source_unchanged'] is not True
            or [(i, name, count) for i, (name, count) in enumerate(STOCK_ROWS)] != [
                (row['mesh_row_ordinal'], row['mesh_name'], row['indexed_vertices']) for row in targets]
            or material != [{'name': PART_NAME, 'shader_label_strings': ['IkCharacter']}]):
        raise ValueError('Expected the three exact native lower-body rows and unique bottoms material')
    pants = targets[2]
    if (pants['declared_stride'] != 48 or pants['matching_index_stream_options'] != [[0, 2]]
            or pants['part_material_names'] != [PART_NAME] or pants['accounted_part_ranges'] != [[0, 4734, PART_NAME]]):
        raise ValueError('Expected the exact named native pants row and stock part')
    palette = pinned(PRIVATE / 'runs' / PALETTE_RUN / 'child.log', PALETTE_SHA)
    donor = palette['diagnostic']['mesh_rows'][0]
    if ((donor['mesh_name'], donor['mesh_row_ordinal'], donor['indexed_vertices'], donor['index_count'])
            != (ROWS[0], 0, 424, 1692) or donor['correlated_buffer_row_ordinal'] != 0
            or (donor['declared_stride'], donor['declared_attributes']) != (48, pants['declared_attributes'])
            or donor['accounted_part_ranges'] != [[0, 1692, VIOLET_PART_NAME]]):
        raise ValueError('Expected the one admitted donor bottoms part with exactly matching declarations')
    mapped = pinned(PRIVATE / 'runs' / DESTINATION_RUN / 'child.log', DESTINATION_SHA)['rows'][ROWS[0]]
    if (mapped['all_active_lanes_have_exact_destination'] is not True
            or mapped['names_missing_from_explicit_za_ids']
            or {row['violet_raw_id']: row['za_raw_id'] for row in mapped['joints']} != EXPECTED_MAP):
        raise ValueError('Expected all five exact bottoms ID destinations')
    return stock, palette, donor


def physical_overlap(donor, target):
    if any(len(box) != 3 or any(len(axis) != 2 or not all(isfinite(v) for v in axis) or axis[0] >= axis[1]
                                 for axis in box) for box in (donor, target)):
        raise ValueError('Expected exact bounded three-dimensional position extents')
    return [min(hi, q) - max(lo, p) for (lo, hi), (p, q) in zip(donor, target)]


def compare_extents(donor, targets):
    bounds = donor['bounded_position_extents_xyz']
    peers = []
    for row in targets:
        current = row['bounded_position_extents_xyz']
        overlap = physical_overlap(bounds, current)
        peers.append({'stock_mesh_name': row['mesh_name'], 'stock_extent_xyz': current,
                      'signed_extent_overlap_xyz': overlap, 'all_axes_have_positive_extent_overlap': min(overlap) > 0})
    return {'donor_extent_xyz': bounds, 'stock_targets': peers,
            'all_kept_peer_and_pants_extents_overlap': all(row['all_axes_have_positive_extent_overlap'] for row in peers)}


def main():
    stock, palette, witness = admitted_fit_inputs()

    def measure(mesh, buffer, _names, budget):
        rows = body_rows(mesh, buffer, BUFFER_LEAF, budget)
        donor, top = rows
        if ((donor['mesh_name'], top['mesh_name']) != ROWS
                or any(donor[field] != witness[field] for field in (
                    'mesh_row_ordinal', 'indexed_vertices', 'index_count', 'declared_stride',
                    'declared_attributes', 'accounted_part_ranges'))
                or donor['matching_index_stream_options'] != [[0, 2]]
                or donor['paired_stream_bytes'] != palette['diagnostic']['buffer_rows'][0]['stream_byte_counts']):
            raise ValueError('Exact donor paired row or recorded stream accounting changed')
        return donor

    mesh, buffer, donor = audit_exact_pair(measure)
    if mesh != palette['mesh'] or buffer != palette['buffer']:
        raise ValueError('Computed donor extents lack exact paired asset provenance')
    comparison = compare_extents(donor, stock['primary_mesh_rows'])
    report = {'kind': 'violet_bottoms_to_named_za_pants_extent_probe', 'stock_receipt_sha256': STOCK_SHA,
              'donor_palette_receipt_sha256': PALETTE_SHA, 'destination_receipt_sha256': DESTINATION_SHA,
              'donor_mesh': mesh, 'donor_buffer': buffer, 'donor_mesh_row': donor['mesh_name'],
              'stock_target_mesh_row': 'lwb_pants_mesh_shape', 'stock_target_mesh_row_ordinal': 2,
              'stock_peers_to_preserve': [name for name, _ in STOCK_ROWS[:2]],
              'stock_material_part_name': PART_NAME, 'exact_bottoms_joint_id_map': EXPECTED_MAP,
              'extent_comparison': comparison, 'matching_full_vertex_declarations_verified': True,
              'uniform_overlay_prepared': False, 'bind_pose_alignment_or_live_fit_verified': False,
              'preserved_peer_surface_contact_verified': False}
    print(json.dumps(report, separators=(',', ':'), allow_nan=False), flush=True)


def self_test():
    donor = {'bounded_position_extents_xyz': [[-.5, .5], [.4, 1.1], [-.2, .2]]}
    peers = [{'mesh_name': 'belt', 'bounded_position_extents_xyz': [[-.4, .4], [.9, 1.], [-.1, .1]]},
             {'mesh_name': 'hole', 'bounded_position_extents_xyz': [[-.3, .3], [.2, .3], [-.1, .1]]},
             {'mesh_name': 'pants', 'bounded_position_extents_xyz': [[-.5, .5], [.15, 1.1], [-.2, .2]]}]
    observed = compare_extents(donor, peers)
    assert not observed['all_kept_peer_and_pants_extents_overlap']
    assert [row['all_axes_have_positive_extent_overlap'] for row in observed['stock_targets']] == [True, False, True]
    donor['bounded_position_extents_xyz'][1][0] = .15
    assert compare_extents(donor, peers)['all_kept_peer_and_pants_extents_overlap']
    print('Uniform bottoms extent and untouched peer synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
