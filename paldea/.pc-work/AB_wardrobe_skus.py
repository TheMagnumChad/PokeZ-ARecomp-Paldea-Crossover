"""Join original wardrobe SKUs to typed shops, message labels and asset sources."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import PurePosixPath
from posixpath import normpath
import re
from struct import unpack_from

from G_species_asset_census import violet_owners
from O_catalogue import read_pinned
from O_closed_anchors import PRIVATE
from W4_area_import import resolve
from W8_luac import load, op
from W17_msg import Msg
from W9_flat import Schema
from violet_scene_academy_render_closure import string_at
from violet_scene_selector import _Budget, _Reader, literal_paths


L_SHA = '39c581d2ee26097c84cd3fd207d7b73ab9143e16f73cf96eaf0a072c61bc8c38'
STEMS = ('dressup_item_data', 'dressup_shop_data', 'dressup_category_data', 'dressup_style_data')
TABLES = {stem: f'world/data/ui/{"dressup_style" if stem == STEMS[3] else "shop/dressup_shop"}/{stem}/{stem}_array'
          for stem in STEMS}
NAMES = 'message/dat/English/common/dressup_item_name'
ASSET_ID = re.compile(r'^(?:(p[012])_)?((?:acc|bag|drs|eyw|ftw|glv|hdw|lgw|ob)\d{4})_(\d{2})(?:_(.*))?$')
ITEM_SLOTS = tuple(f'dressup_itemid_{i}' for i in range(1, 176))
LUA_SHA = 'c1a4f4e2625912cf0b739a642a79ba3357df0557a544b92da22a6cb139de2815'
PRESENTATION = ('appli/data/dressup/dressup_model_area_00.arc',
                'appli/data/dressup/dressup_top_00_eng.arc',
                'appli/data/dressup/view_dressup_header_00.truiv')


def checked(path, sources, proof):
    owner, data, refusal = sources[path]
    if refusal or data is None:
        raise ValueError(f'Exact wardrobe data unavailable: {path}: {refusal}')
    proof[path] = {'pack': owner, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}
    return data


def original_tables(proof):
    paths = [p + suffix for p in TABLES.values() for suffix in ('.bin', '.bfbs')]
    sources = resolve([*paths, NAMES + '.dat', NAMES + '.tbl', *PRESENTATION], seconds=16, limit=8 << 20)
    rows = [Schema(checked(p + '.bfbs', sources, proof)).decode(checked(p + '.bin', sources, proof))['values']
            for p in TABLES.values()]
    dat, tbl = (checked(NAMES + suffix, sources, proof) for suffix in ('.dat', '.tbl'))
    messages = Msg(dat, tbl)
    if (tuple(map(len, rows)) != (1694, 74, 28, 186) or len(messages.labels) != 1891
            or len(messages.index) != len(messages.labels) or messages.max_label != 'msg_dressup_item_name_max'
            or not messages.roundtrip_ok(dat, tbl)):
        raise ValueError('Unexpected wardrobe table sizes')
    for path in PRESENTATION:
        checked(path, sources, proof)
    return rows, messages.index


def relative(origin, literal):
    candidate = literal if literal.startswith('chara/') else normpath(
        (PurePosixPath(origin).parent / literal).as_posix())
    if not candidate.startswith('chara/') or '..' in candidate.split('/'):
        raise ValueError('Wardrobe asset reference escaped the character namespace')
    return candidate


def model_dependencies(catalogue, proof):
    files = {entry['logical_path']: (key, entry['owner']) for key, family in catalogue.items()
             for assets in family.values() for entry in assets}
    if len(files) != 535:
        raise ValueError('Task L asset roster changed')
    candidates = {PurePosixPath(path).with_suffix('.trmdl').as_posix() for path in files
                  if PurePosixPath(path).parts[1] in ('model_pc', 'model_ob')}
    owners = violet_owners(candidates)
    if len(owners) != 188 or any(len(value) != 1 for value in owners.values()) or owners.keys() != candidates:
        raise ValueError('Static model companion roster changed')

    models = resolve(sorted(candidates), seconds=30, limit=20 << 20)
    by_key, materials = defaultdict(list), {}
    for path in sorted(candidates):
        data = checked(path, models, proof)
        key = ASSET_ID.fullmatch(PurePosixPath(path).stem)
        if key is None:
            raise ValueError(f'Unexpected original model selector: {path}')
        by_key[key.groups()[:3]].append(path)
        materials[path] = sorted({relative(path, literal) for literal in literal_paths(data, _Budget())
                                  if literal.endswith('.trmtr')})

    material_paths = {path for values in materials.values() for path in values}
    sources = resolve(sorted(material_paths), seconds=30, limit=20 << 20)
    binding, stock_colors = {}, {}
    for path in sorted(material_paths):
        body = checked(path, sources, proof)
        reader = _Reader(memoryview(body), _Budget())
        refs = set()
        colors = []
        for at in reader.root.vector(1, 128, required=True):
            row = reader.table(at)
            for item in row.vector(2, 128):
                texture = reader.table(item)
                if texture.field(1) is None:
                    continue
                literal = string_at(texture, 1).decode('ascii')
                if literal.endswith('.bntx'):
                    refs.add((string_at(texture, 0).decode('ascii'), relative(path, literal)))
            for item in row.vector(7, 128):
                parameter = reader.table(item)
                name = string_at(parameter, 0).decode('ascii')
                value_at = parameter.field(1, 16)
                if re.search(r'color|tint', name, re.I) and value_at is not None:
                    colors.append({'material_name': string_at(row, 0).decode('ascii'), 'parameter': name,
                                   'stock_rgba': list(unpack_from('<4f', reader.data, value_at))})
        binding[path] = sorted(refs)
        stock_colors[path] = colors
    texture_owners = violet_owners({path for rows in binding.values() for _, path in rows})
    dependencies = {model: {'materials': linked, 'textures': [
        {'material': material, 'role': role, 'path': path, 'owners': texture_owners.get(path, [])}
        for material in linked for role, path in binding[material]]} for model, linked in materials.items()}
    return files, by_key, dependencies, stock_colors


def verify_unlock_source():
    raw = (PRIVATE / 'lua-select-01/session/game/dump/selected-main.blua').read_bytes()
    if sha256(raw).hexdigest() != LUA_SHA:
        raise ValueError('The original wardrobe unlock script changed')
    roots = load(raw)['protos']
    for index, expected in ((23376, {'unlockType', 'dressup_itemid'}),
                            (27930, {'FSYS_DRESSUP_UNLOCK_01', 'FSYS_DRESSUP_UNLOCK_02'}),
                            (27931, {'FSYS_DRESSUP_UNLOCK_01', 'FSYS_DRESSUP_UNLOCK_02'})):
        found = set(roots[index]['k']) | {value for child in roots[index]['protos'] for value in child['k']}
        if not expected <= found:
            raise ValueError('The exact wardrobe shop tier operands changed')
    for word, item in ((11, 2409), (25, 2483)):
        code = roots[27929]['code'][word]
        if op(code) != 'LOADI' or (code >> 15) - 65535 != item:
            raise ValueError('The exact wardrobe unlock item changed')
    return {'lua_sha256': LUA_SHA, 'shop_row_consumer': 23376, 'fashion_category': 5,
            'possession': 27929, 'flag_getter': 27930, 'flag_setter': 27931}


def build():
    retained = read_pinned('chatgpt/L/wardrobe_owners_03.json', L_SHA)
    proof = {}
    (items, assortments, categories, styles), labels = original_tables(proof)
    assets, models, dependencies, stock_colors = model_dependencies(retained['family_entries'], proof)
    gate_evidence = verify_unlock_source()
    counts = Counter(row['dressup_itemid'] for row in items)
    if {key for key, value in counts.items() if value > 1} != {5422, 5444}:
        raise ValueError('Wardrobe duplicate ID set changed')
    shops = defaultdict(list)
    for shop in assortments:
        for column in ITEM_SLOTS:
            item = shop[column]
            if item:
                if item not in counts:
                    raise ValueError('A shop references an unidentified wardrobe item')
                shops[item].append({'shop': shop['shopid'], 'unlock_type': shop['unlockType'],
                                    'slot': int(column.rsplit('_', 1)[1])})
    if {row['shopid'] for row in assortments} != {row['shopid'] for row in categories}:
        raise ValueError('Shop category coverage changed')

    sku_rows, by_family = [], defaultdict(list)
    for ordinal, row in enumerate(items):
        match = ASSET_ID.fullmatch(row['modelLabel'])
        if match is None or row['name'] not in labels or row['subname'] not in labels and row['subname'] != '0':
            raise ValueError(f'Unrecognized original wardrobe SKU: {ordinal}')
        body, family, shape, variant = match.groups()
        candidates = models[(body, family, shape)]
        if len(candidates) != 1:
            raise ValueError(f'Ambiguous or missing exact geometry family at wardrobe row {ordinal}')
        key = row['dressup_itemid']
        same_suffix = f'FEVT_SERI_DRESSUP_{key}'
        sku_rows.append({'row': ordinal, **row, 'asset_family': family, 'geometry_shape': shape,
                         'model': candidates[0], 'model_join': 'exact_stem' if PurePosixPath(candidates[0]).stem
                         == row['modelLabel'] else 'exact_family_body_shape_only',
                         'message_name_ordinal': labels[row['name']], 'palette_label_ordinal': labels.get(row['subname']),
                         'original_variant_suffix': variant, 'shop_slots': shops.get(key, []),
                         'duplicate_item_id': counts[key] != 1,
                         'same_suffix_flag_candidate': same_suffix if same_suffix in retained['candidate_unlock_literals'] else None})
        by_family[family].append(ordinal)
    asset_rows = {path: {'family': family, 'pack': owner, 'same_family_sku_rows': by_family[family]}
                  for path, (family, owner) in assets.items()}
    auction_candidates = [row['row'] for row in sku_rows if row['same_suffix_flag_candidate'] and not row['shop_slots']]
    if len(auction_candidates) != 8 or sum(map(len, shops.values())) != 1584:
        raise ValueError('The wardrobe purchase and candidate auction joins changed')
    return {'task_l_sha256': L_SHA, 'sources': proof, 'shop_categories': categories, 'face_style_rows': styles,
            'sku_rows': sku_rows, 'task_l_assets': asset_rows, 'model_dependencies': dependencies,
            'stock_material_color_parameters': stock_colors, 'auction_candidate_rows': auction_candidates,
            'shop_only_gate_types': {'NONE': {'tier': 0},
                                     'OSYARE_CARD1': {'tier': 1, 'original_key_item': 2409,
                                                      'fashion_flag': 'FSYS_DRESSUP_UNLOCK_01'},
                                     'OSYARE_CARD2': {'tier': 2, 'original_key_item': 2483,
                                                      'fashion_flag': 'FSYS_DRESSUP_UNLOCK_02'}},
            'shop_gate_evidence': gate_evidence,
            'candidate_flag_literals': retained['candidate_unlock_literals'],
            'scope': 'Typed item/shop membership, source variant labels and stock geometry/material bindings. Exact per-variant live material assignment remains open.'}


if __name__ == '__main__':
    result = build()
    target = PRIVATE / 'chatgpt' / 'AB' / 'wardrobe_skus_01.json'
    if target.resolve() != target:
        raise ValueError('Wardrobe index output path is redirected')
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()
    if target.exists():
        if target.read_bytes() != payload:
            raise ValueError('Existing wardrobe index differs from its pinned inputs')
    else:
        with target.open('xb') as out:
            out.write(payload)
    skus = result['sku_rows']
    deps = result['model_dependencies']
    print(json.dumps({'skus': len(skus), 'sku_model_count': len({row['model'] for row in skus}),
                      'known_assets': len(result['task_l_assets']), 'model_candidates': len(deps),
                      'unowned_texture_paths': len({row['path'] for obj in deps.values() for row in obj['textures']
                                                  if len(row['owners']) != 1}),
                      'sha256': sha256(payload).hexdigest()}))
