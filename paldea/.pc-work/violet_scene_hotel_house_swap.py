"""Use the native Hotel model component to test the privately staged Violet house assets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_hotel_house_stage import DONOR, MODEL, donor_payloads
from violet_scene_station_assets import HOUSE_SWAP_ASSET_SET, LAYER, checked_payloads, native_delivery, receipt, write_files
from violet_scene_stage import DATA, LAYER as SCENE_LAYER, _Budget, archive_members, fnv, index_romfs, source_stamp
from za_native_scene_delivery import ingredient, label


CONTROL = 'supplied-hotel-model-identity-01'
PAIR_CONTROL = 'supplied-hotel-pair-identity-01'
COMPATIBLE_DONOR = 'violet-hotel-house-stmat-col-01'
SHIFTED_PAIR = 'violet-hotel-house-main-z55-01'
NATIVE_MODEL = 'field/model/t1/t1_i/t1_i001/t1_i001.trmdl'
NATIVE_COLLIDER = 'field/model/t1/t1_i/t1_i001/t1_i001_col.trcol'
DONOR_COLLIDER = 'field_graphic/common_model/a_com_house_a02/a_com_house_a02_col.trcol'
DONOR_COLLIDER_SHA = 'f986a4d91053d9411a4a03c30a113b6a733ecdc76208e93adff9511c9ce4bafc'
DONOR_MESH = PurePosixPath(MODEL).with_suffix('.trmsh').as_posix()
DONOR_BUFFER = PurePosixPath(MODEL).with_suffix('.trmbf').as_posix()
HOUSE_SHIFT = (0.0, 0.0, 5.5)


def rebase(model, source_assets, *, collider=None, count=39):
    donor_dir = PurePosixPath(MODEL).parent
    native_dir = PurePosixPath(model).parent
    staged = []
    for source, payload in source_assets:
        source_path = source['logical_path']
        relative = PurePosixPath(source_path).relative_to(donor_dir)
        if len(relative.parts) != 1:
            raise ValueError('Expected same-directory house assets')
        if source_path == MODEL:
            path = model
        elif source_path == DONOR_COLLIDER and collider:
            path = collider
        else:
            path = (native_dir / relative).as_posix()
        staged.append(({'logical_path': path, 'relative_file': (LAYER / path).as_posix(),
                        'donor_path': source_path, 'size': source['size'], 'sha256': source['sha256']}, payload))
    paths = {row['logical_path'] for row, _ in staged}
    expected = {model, collider} if collider else {model}
    if len(paths) != count or {path for path in paths if path.endswith(('.trmdl', '.trscn', '.trcol'))} != expected:
        raise ValueError('Unexpected set of house render and collision dependencies')
    return staged, paths


def shift_house_z(source_assets, conversion):
    from violet_scene_house_collision_shift import translate_house_z
    from violet_scene_house_render_translate import translate_render_assets

    paths = (MODEL, DONOR_MESH, DONOR_BUFFER, DONOR_COLLIDER)
    rows = {row['logical_path']: (row, payload) for row, payload in source_assets}
    if len(rows) != len(source_assets) or not set(paths) <= rows.keys():
        raise ValueError('Expected the exact render and collision dependency closure for the House shift')
    if (rows[DONOR_COLLIDER][0]['sha256'], conversion['converted_sha256']) != (DONOR_COLLIDER_SHA, DONOR_COLLIDER_SHA):
        raise ValueError('Expected the unchanged verified House collider before translation')
    model, mesh, buffer, collision = (rows[path][1] for path in paths)
    rendered, render_proof = translate_render_assets(
        model, mesh, buffer, receipt(DATA / 'violet-house-render-mesh-position-02.json'), _Budget())
    item_records = receipt(DATA / 'violet-collision-item-types-01.json')['za_native']['resolved_item_records']
    native_proof = receipt(DATA / 'violet-native-collision-quantization-01.json')
    shifted_collision, collision_proof = translate_house_z(
        collision, item_records, native_proof, expected_sha256=DONOR_COLLIDER_SHA)
    replacements = dict(zip(paths, (*rendered, shifted_collision), strict=True))
    if (tuple(render_proof['translation_xyz']) != HOUSE_SHIFT or tuple(collision_proof['translation_xyz']) != HOUSE_SHIFT
            or render_proof['translated_sha256'] != [sha256(payload).hexdigest() for payload in rendered]
            or collision_proof['shifted_sha256'] != sha256(shifted_collision).hexdigest()):
        raise ValueError('Render and collision translators did not verify the exact shifted assets')
    if (any(not isinstance(payload, bytes) or len(payload) != len(rows[path][1]) for path, payload in replacements.items())
            or replacements[DONOR_BUFFER] == buffer or shifted_collision == collision):
        raise ValueError('Expected in-place translated mesh positions and collision geometry')
    edited = []
    for row, payload in source_assets:
        path = row['logical_path']
        if path in replacements:
            payload = replacements[path]
            row = {**row, 'sha256': sha256(payload).hexdigest()}
        edited.append((row, payload))
    return edited, {'translation_xyz': HOUSE_SHIFT, 'render': render_proof, 'collision': collision_proof}


def write_ingredient(name, manifest, payloads):
    root = ingredient(name)
    root.mkdir(parents=True)
    write_files(root, payloads)
    with (root / 'receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'ingredient': name, 'files': len(payloads), 'model_replacements': 1,
                      'collision_replacements': int(manifest['delivery_mode'] == 'pair')}), flush=True)


def render_only_rows(source, model, pack):
    if (source['kind'] != 'violet_station_asset_substitution' or source['delivery_mode'] != 'pair'
            or source['native_control'] != PAIR_CONTROL or source['native_run'] != PAIR_CONTROL
            or source['donor_ingredient'] != COMPATIBLE_DONOR or not source['sources_unchanged']
            or source['native_scene_owner_replaced'] is not False
            or source['native_pair'] != {'model': model, 'collision': NATIVE_COLLIDER, 'pack': pack}):
        raise ValueError('Expected the staged shifted House pair at the verified Hotel aliases')
    rows = source['files']
    if len(rows) != 15 or len({row['logical_path'].casefold() for row in rows}) != 15:
        raise ValueError('Expected fifteen distinct files in the shifted House pair')
    verified, _ = rebase(model, [({**row, 'logical_path': row['donor_path']}, None) for row in rows],
                         collider=NATIVE_COLLIDER, count=15)
    if [row for row, _ in verified] != rows:
        raise ValueError('Shifted render alias inventory differs from the original stage')
    translation = source['house_local_translation']
    digests = {row['donor_path']: row['sha256'] for row in rows}
    if (tuple(translation['translation_xyz']) != HOUSE_SHIFT
            or [digests[path] for path in (MODEL, DONOR_MESH, DONOR_BUFFER)] != translation['render']['translated_sha256']
            or digests[DONOR_COLLIDER] != translation['collision']['shifted_sha256']):
        raise ValueError('Shifted render or paired collision digests differ from the generated proof')
    return [row for row in rows if row['logical_path'] != NATIVE_COLLIDER], translation['render']


def stage_shifted_render_only(name):
    model, collider, pack = native_delivery(CONTROL, CONTROL, model_only=True)
    if model != NATIVE_MODEL or collider is not None:
        raise ValueError('Expected the verified Hotel native model-only control')
    source_root = ingredient(SHIFTED_PAIR)
    source = receipt(source_root / 'receipt.json')
    rows, render_proof = render_only_rows(source, model, pack)
    payloads = checked_payloads(source_root, rows, LAYER)
    manifest = {'kind': 'violet_station_asset_substitution', 'delivery_mode': 'model_only',
                'native_control': CONTROL, 'native_run': CONTROL, 'native_model': {'logical_path': model, 'pack': pack},
                'donor_ingredient': COMPATIBLE_DONOR, 'paired_comparison_ingredient': SHIFTED_PAIR,
                'stock_collision_path': NATIVE_COLLIDER, 'files': rows, 'sources_unchanged': True,
                'native_scene_owner_replaced': False, 'visible_geometry_verified': False,
                'house_local_translation': {'translation_xyz': HOUSE_SHIFT, 'render': render_proof}}
    write_ingredient(name, manifest, payloads)


def stage(name, *, compatible=False, replace_collider=False, shift_z=False):
    if replace_collider and not compatible:
        raise ValueError('The collider trial requires the compatible render bundle')
    if shift_z and not replace_collider:
        raise ValueError('The House shift requires the exact paired render and collision replacement')
    control = PAIR_CONTROL if replace_collider else CONTROL
    model, collider, pack = native_delivery(control, control, model_only=not replace_collider)
    if model != NATIVE_MODEL or collider != (NATIVE_COLLIDER if replace_collider else None):
        raise ValueError('Unexpected native Hotel asset paths')
    if compatible:
        donor_root = ingredient(COMPATIBLE_DONOR)
        donor = receipt(donor_root / 'receipt.json')
        if donor['kind'] != 'violet_scene_part' or not donor['sources_unchanged'] or len(donor['files']) != 16:
            raise ValueError('Invalid compatible paired House ingredient')
        rows = [row for row in donor['files']
                if not row['logical_path'].endswith('.trscn')
                and (replace_collider or not row['logical_path'].endswith('.trcol'))]
        source_assets = checked_payloads(donor_root, rows, SCENE_LAYER)
    else:
        _, source_assets = donor_payloads()
    translation = None
    if shift_z:
        source_assets, translation = shift_house_z(source_assets, donor['collision_conversion'])
    count = (15 if replace_collider else 14) if compatible else 39
    staged, paths = rebase(model, source_assets, collider=collider, count=count)
    replacements = {model, collider} if collider else {model}
    image = DATA / 'za/romfs.bin'
    stamp = source_stamp(image)
    owners = archive_members(image, stamp[0], {fnv(path) for path in paths}, _Budget())
    native_loose = {row['path'].casefold() for row in index_romfs(image)}
    if (any(owners[fnv(path)] != [pack] for path in replacements)
            or any(owners[fnv(path)] or path.casefold() in native_loose for path in paths - replacements)):
        raise ValueError('Unexpected native owner for the house render files')
    if source_stamp(image) != stamp:
        raise ValueError('Native source changed during staging')
    manifest = {'kind': 'violet_station_asset_substitution',
                'native_control': control, 'native_run': control, 'delivery_mode': 'pair' if collider else 'model_only',
                'donor_ingredient': COMPATIBLE_DONOR if compatible else DONOR,
                'files': [row for row, _ in staged], 'sources_unchanged': True,
                'native_scene_owner_replaced': False, 'visible_geometry_verified': False}
    if not compatible:
        manifest['asset_set'] = HOUSE_SWAP_ASSET_SET
    if collider:
        manifest['native_pair'] = {'model': model, 'collision': collider, 'pack': pack}
        manifest['collision_conversion'] = donor['collision_conversion']
    else:
        manifest['native_model'] = {'logical_path': model, 'pack': pack}
    if translation is not None:
        manifest['house_local_translation'] = translation
    write_ingredient(name, manifest, staged)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ingredient', type=label, required=True)
    parser.add_argument('--compatible-materials', action='store_true')
    parser.add_argument('--translated-collision', action='store_true')
    parser.add_argument('--shift-house-z', action='store_true')
    parser.add_argument('--reuse-shifted-render', action='store_true')
    args = parser.parse_args()
    if args.reuse_shifted_render:
        if args.compatible_materials or args.translated_collision or args.shift_house_z:
            parser.error('--reuse-shifted-render uses the exact previously staged pair')
        stage_shifted_render_only(args.ingredient)
    else:
        stage(args.ingredient, compatible=args.compatible_materials, replace_collider=args.translated_collision,
              shift_z=args.shift_house_z)
