"""Pair the working outfit replay with only its native shared lower albedo replaced."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from story_avatar_stock_lwb_albedo_identity import LOGICAL, NAME as STOCK_IDENTITY, SIZE as STOCK_SIZE
from story_avatar_uniform_bottoms_color_binding import TOP_READBACK, TOP_READBACK_SHA
from story_avatar_uniform_bottoms_pilot import mounted_readback, pose_capture_digests
from story_avatar_uniform_native_skin_pilot import LAYER
from story_avatar_uniform_shorts_color_pilot import (
    ALIAS, NAME as SPLIT, ORIGINAL_COLOR_SHA, PREFLIGHT, PREFLIGHT_SHA, SOURCE_SHA, TOP_CONTROL_SHA, baseline,
)
from story_avatar_uniform_shorts_material_change import SPLIT_STAGE, SPLIT_SHA
from story_avatar_uniform_top_albedo_pilot import LIVE as TOP_LIVE, RUN as TOP_RUN, checked_texture
from story_avatar_uniform_top_bntx import container
from story_avatar_uniform_trace import bounded, pinned
from verify_violet_academy_walk_runtime import completed_run
from violet_scene_stage import asset_path
from za_native_scene_delivery import QA, ingredient
from za_native_trace_packs import PRIVATE


NAME, RUN = 'violet-shorts-lwb-albedo-01', 'za-uniform-shorts-albedo-01'
LIVE = 'paldea-story-avatar-za-uniform-shorts-albedo-01'
IDENTITY = 'paldea-story-avatar-lwb-albedo-identity-readback-01'
IDENTITY_SHA = 'a21b21a7f4fb6bab4712b0b96ee42b7d03f4ff5419b4f93d8b007f26b8370d0a'
DONOR_BYTES = 356464
RELATIVE = LAYER / asset_path(LOGICAL)


def control():
    here = Path(__file__).resolve().parent
    top = pinned(here / f'story-avatar-{TOP_RUN}.json', TOP_CONTROL_SHA)
    trial = json.loads(bounded(here / f'story-avatar-{RUN}.json', 4096)[0])
    if trial != (top | {'label': RUN, 'violet_uniform_bottoms_pilot_ingredient': NAME}):
        raise ValueError('Expected the exact working five-file poses and inputs with only a lower albedo added')
    return trial


def admission():
    preflight = pinned(PRIVATE / 'runs' / PREFLIGHT / 'child.log', PREFLIGHT_SHA)
    identity = pinned(PRIVATE / 'runs' / IDENTITY / 'child.log', IDENTITY_SHA)
    split = pinned(PRIVATE / 'runs' / SPLIT_STAGE / 'child.log', SPLIT_SHA)
    top = pinned(PRIVATE / 'runs' / TOP_READBACK / 'child.log', TOP_READBACK_SHA)
    source, = (row for row in split['files'] if row['logical_path'] == ALIAS)
    stock = identity['exact_stock_texture_loose_read']
    donor = preflight['donor']
    lower = preflight['stock']
    if (preflight['kind'] != 'exact_shorts_color_split_layout_preflight' or preflight['compatibility_prerequisites_met'] is not True
            or donor['archive_member']['decoded_sha256'] != SOURCE_SHA or lower['logical_path'] != LOGICAL
            or lower['archive_member']['decoded_sha256'] != ORIGINAL_COLOR_SHA
            or (donor['container']['format'], donor['container']['width'], donor['container']['height'], donor['container']['mips'])
            != (8198, 512, 512, 10) or preflight['stock_material_consumer_rows_to_retain'] != [0, 1]
            or preflight['new_binding_mesh_row_ordinal'] != 2
            or identity['run'] != STOCK_IDENTITY or identity['loose_native_delivery_complete'] is not True
            or (stock['logical_path'], stock['mounted_sha256'], stock['native_contiguous_read_bytes'])
            != (LOGICAL, ORIGINAL_COLOR_SHA, STOCK_SIZE)
            or (source['relative_file'], source['size'], source['sha256']) != ((LAYER / asset_path(ALIAS)).as_posix(), DONOR_BYTES, SOURCE_SHA)
            or split['preflight_sha256'] != PREFLIGHT_SHA or top['run'] != TOP_RUN or len(top['mounted_full_read_bytes']) != 5
            or LOGICAL in top['mounted_full_read_bytes'] or top['all_four_original_geometry_payloads_unchanged'] is not True):
        raise ValueError('Exact donor, stock loose-path identity, shared rows or live top/geometry provenance changed')
    if json.loads(bounded(ingredient(SPLIT) / 'receipt.json', 16 * 1024)[0]) != split:
        raise ValueError('Expected the sealed already-staged donor BNTX source')
    return source, donor['container']


def manifest():
    return {'kind': 'violet_lower_albedo_on_stock_shared_path_diagnostic', 'bntx_preflight_sha256': PREFLIGHT_SHA,
            'stage_source_receipt_sha256': SPLIT_SHA, 'stock_loose_readback_sha256': IDENTITY_SHA,
            'prior_top_and_geometry_readback_sha256': TOP_READBACK_SHA,
            'files': [{'logical_path': LOGICAL, 'relative_file': RELATIVE.as_posix(), 'size': DONOR_BYTES, 'sha256': SOURCE_SHA}],
            'stock_lower_material_consumer_rows': [0, 1, 2], 'shared_stock_belt_and_pantshole_appearance_may_change': True,
            'new_material_or_mesh_payloads': 0, 'native_appearance_verified': False}


def stage():
    root = ingredient(NAME)
    if root.exists():
        raise ValueError('Expected a fresh private lower albedo variant')
    control()
    source, expected_container = admission()
    result = manifest()
    row, = result['files']
    texture = checked_texture(bounded(ingredient(SPLIT) / source['relative_file'], DONOR_BYTES)[0], row)
    if container(texture) != expected_container:
        raise ValueError('Staged donor embedded name, dimension or format changed')
    with TemporaryDirectory(dir=root.parent, prefix=f'.{NAME}-') as scratch:
        dest = Path(scratch)
        path = dest / RELATIVE
        path.parent.mkdir(parents=True)
        with path.open('xb') as stream:
            stream.write(texture)
        checked_texture(bounded(path, DONOR_BYTES)[0], row)
        (dest / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        dest.rename(root)
    print(json.dumps(result, separators=(',', ':')), flush=True)


def prepared():
    admission()
    root = ingredient(NAME)
    report = json.loads(bounded(root / 'receipt.json', 16 * 1024)[0])
    if report != manifest():
        raise ValueError('Expected the exact lower one-file variant receipt')
    row, = report['files']
    textures = baseline()
    if len(textures) != 5 or LOGICAL in textures or any(path.endswith('.trmtr') for path in textures):
        raise ValueError('Expected only the approved top texture and four geometry files before the new lower color')
    payload = checked_texture(bounded(root / RELATIVE, DONOR_BYTES)[0], row)
    return textures | {LOGICAL: payload}


def mount_shared_lower_albedo(name, data):
    if name != NAME or data != QA / RUN / 'data' or data.resolve(strict=True) != data or (data / 'mods').exists():
        raise ValueError('Expected a fresh matched private lower albedo replay')
    control()
    for logical, body in prepared().items():
        path = data / LAYER / asset_path(logical)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(body)


def verify():
    trial = control()
    for name, job in ((TOP_RUN, TOP_LIVE), (RUN, LIVE)):
        completed_run(QA / name, job, trial['capture_frames'])
        native = json.loads(bounded(QA / name / 'receipt.json', 32 * 1024)[0])
        if native['global_input_or_desktop_switch'] is not False:
            raise ValueError('Expected matched native input isolation')
    assets = prepared()
    out = QA / RUN
    data = out / 'data'
    files = {LAYER / asset_path(name): body for name, body in assets.items()}
    if {path.relative_to(data) for path in (data / 'mods').rglob('*') if path.is_file()} != files.keys():
        raise ValueError('Expected exactly the five preserved overlay files and new lower albedo')
    reads = mounted_readback(out, {'files': [{'logical_path': name, 'size': len(body)} for name, body in assets.items()]}, files)
    print(json.dumps({'run': RUN, 'mounted_full_read_bytes': reads, 'prior_five_overlay_payloads_byte_identical': True,
                      'stock_lower_material_is_shared': True, 'same_pose_capture_digests': pose_capture_digests((TOP_RUN, RUN)),
                      'manual_shorts_belt_and_pantshole_appearance_review_required': True}, separators=(',', ':')), flush=True)


def self_test():
    control()
    source, expected = admission()
    row, = manifest()['files']
    assert source['sha256'] == row['sha256'] == SOURCE_SHA and source['relative_file'] != row['relative_file']
    assert expected['embedded_image_name'] != Path(LOGICAL).stem
    print('Exact donor source metadata, shared consumers, loose identity and matched replay checks passed.')


if __name__ == '__main__':
    {'stage': stage, 'verify': verify, 'self-test': self_test}[sys.argv[1]]()
