"""Verify only the original and stock lower-body base-color binding rows."""

import json
from pathlib import PurePosixPath
import sys
from time import monotonic

from story_avatar_footwear_closure import owner_edges
from story_avatar_native_lwb_body_probe import PACK, PACK_BYTES, PACK_START, STOCK_READ, exact_stock_member
from story_avatar_native_lwb_trace import admitted_stock_reads
from story_avatar_uniform_bottoms_fit_probe import admitted_fit_inputs
from story_avatar_uniform_cloth_color_binding import PRIOR, PRIOR_SHA, exact_color, lookup_color, texture_tables
from story_avatar_uniform_material_probe import MATERIAL, read_violet_material
from story_avatar_uniform_top_bntx import checked_directory
from story_avatar_uniform_trace import IMAGE, pinned
from violet_mother_model_closure import asset_candidates
from violet_scene_dependencies import Archive, _Budget, fnv
from violet_scene_stage import source_stamp
from za_native_trace_packs import INPUT, PRIVATE


TOP_READBACK = 'paldea-story-avatar-uniform-top-albedo-readback-01'
TOP_READBACK_SHA = '230300c120b1026f5b35e71089a32f2ece4f881c688f163580013aa5af9a9d50'
STOCK_MATERIAL = 'ik_chara/model_pc/p2_lwb0001_00_wide/p2_lwb0001_00.trmtr'
MATERIAL_CAP = 16 * 1024


def admission():
    prior = pinned(PRIVATE / 'runs' / PRIOR / 'child.log', PRIOR_SHA)
    if (prior['all_original_part_names_uniquely_bound'] is not True or prior['texture_payloads_decoded'] != 0
            or prior['violet']['materials'][0] != {'name': 'bottoms02', 'shader_label_strings': ['Standard']}
            or sum(row['material_ordinal'] == 0 for row in prior['violet']['binding_parse_failures']) != 7):
        raise ValueError('Expected the exact previously located original lower material')
    stock, _, donor = admitted_fit_inputs()
    material = stock['material']
    consumers = [{'mesh_row_ordinal': row['mesh_row_ordinal'], 'mesh_name': row['mesh_name']}
                 for row in stock['primary_mesh_rows'] if 'bottoms' in row['part_material_names']]
    if (material['logical_path'], material['archive_member']['member_hash']) != (STOCK_MATERIAL, '63b343c49b4a1576') or (
            [row['mesh_row_ordinal'] for row in consumers] != [0, 1, 2]
            or donor['accounted_part_ranges'] != [[0, 1692, 'bottoms02']]):
        raise ValueError('Expected a single stock material row shared by the exact three native lower consumers')
    live = pinned(PRIVATE / 'runs' / TOP_READBACK / 'child.log', TOP_READBACK_SHA)
    if (live['run'] != 'za-uniform-top-albedo-01' or len(live['mounted_full_read_bytes']) != 5
            or live['all_four_original_geometry_payloads_unchanged'] is not True):
        raise ValueError('Expected the completed matched top color plus unchanged lower graft control')
    return prior['violet'], material, consumers


def select_color(rows):
    colors = [row['direct_text'] for row in rows if row['direct_text'].get(0) == 'BaseColorMap']
    if len(colors) != 1:
        return None
    fields, = colors
    path = fields.get(1, '')
    return path if path.endswith('.bntx') and fields.get(2, path) == path else None


def stock_material(expected, budget):
    if STOCK_READ not in admitted_stock_reads():
        raise ValueError('Exact native lower-body material lacks the admitted stock pack read')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    checked_directory(image, before, PACK, (STOCK_MATERIAL,), budget)
    ordinal, start, width, millis = STOCK_READ
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs.get(fnv(PACK)) != (PACK_START, PACK_BYTES):
            raise ValueError('Exact native lower-body pack interval changed')
        archive.read_pack(PACK, maximum_width=PACK_BYTES)
        entry, payload = exact_stock_member(archive, STOCK_MATERIAL, [(ordinal, start, start + width, millis)], MATERIAL_CAP)
        if entry != {key: expected[key] for key in entry} or set(archive.opened) != {PACK} or archive.total_read != PACK_BYTES:
            raise ValueError('Native lower material digest or read scope changed')
    return image, before, payload


def main():
    prior, expected_stock, consumers = admission()
    budget = _Budget()
    budget.deadline = monotonic() + 16
    donor_stamp, donor, original = read_violet_material(budget)
    if donor != {key: prior[key] for key in donor}:
        raise ValueError('Original lower material member digest or coverage changed')
    rows = texture_tables(original, 'bottoms02', 'Standard', budget)
    if len(rows) != 7:
        raise ValueError('Expected the exact original `bottoms02` binding vector extent')
    donor_color = select_color(rows)
    owner = None
    if donor_color:
        paths = asset_candidates(donor_color, folder=str(PurePosixPath(MATERIAL).parent))
        owner = owner_edges(IMAGE, donor_stamp[0], {donor_color: paths}, budget)[donor_color]
    image, stock_stamp, stock = stock_material(expected_stock, budget)
    native_rows = texture_tables(stock, 'bottoms', 'IkCharacter', budget)
    native_color = select_color(native_rows)
    target = lookup_color(image, stock_stamp, STOCK_MATERIAL, exact_color(native_rows), budget)
    if source_stamp(IMAGE) != donor_stamp or source_stamp(image) != stock_stamp:
        raise ValueError('Material input image changed during read-only lookup')
    print(json.dumps({'kind': 'exact_uniform_bottoms_base_color_binding_preflight', 'top_albedo_control_sha256': TOP_READBACK_SHA,
                      'donor_bottoms02_base_color_literal': donor_color, 'donor_color_directory_link': owner,
                      'stock_bottoms_base_color_literal': native_color, 'stock_color_directory_link': target,
                      'stock_shared_material_consumers': consumers,
                      'existing_shorts_texture_alias_independent_of_belt_and_cuff': False,
                      'original_donor_texture_activation_or_runtime_compatibility_verified': False,
                      'textures_decoded': 0, 'material_descriptors_decoded': 2, 'payloads_written': 0},
                     allow_nan=False, separators=(',', ':')), flush=True)


def self_test():
    admission()
    roles = [{'direct_text': {0: 'BaseColorMap', 1: '../../share/example/example_alb.bntx'}}]
    assert select_color(roles) == '../../share/example/example_alb.bntx'
    assert select_color([*roles, *roles]) is None
    assert select_color([{'direct_text': roles[0]['direct_text'] | {2: 'different.bntx'}}]) is None
    print('Exact retained material admission and synthetic color role/refusal controls passed')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif len(sys.argv) == 1:
        main()
    else:
        raise SystemExit('Unexpected argument')
