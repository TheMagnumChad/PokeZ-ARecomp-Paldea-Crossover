"""Project the selected SV DLC lighting and resident centrepiece in memory."""
from hashlib import sha256
from pathlib import PurePosixPath
from struct import pack, pack_into
from unittest.mock import patch

import BC3_assets as bc3
import BC_assets as bc
import W4_scene_write as scene
import W4Z_area_zero as az
from W9_archive import Game
from W9_flat import Schema
from probe_world_resources import _Budget, _Reader


MANAGER = 'world/scene/parts/field/field_system/area_management_/area_management_0.trscn'
RESIDENT = 'world/scene/parts/field/unity_output_2/dlc2_resident_/dlc2_resident_0.trscn'
DOME = 'objects_un_dlc2_domeobj01'
REGIONS = {'p1_dk1v': 1, 'p1_db2v': 2}
KEEP = bc3.KEEP | {
    'Sky': {3: ('SkyEnable', 'SkySunUseDirectionalLight', 'LightShaftEnable', 'LightShaftIntensity',
                'LightShaftBloomThreshold', 'LightShaftBloomFade', 'LightShaftTarget'), 4: ('LightShaftTintColor',), 5: ()},
    'Fog': {3: ('FogIntensity', 'DistanceFogNear', 'DistanceFogFar', 'HorizonFogNear', 'HorizonFogFar'),
            4: ('DistanceFogColorNear', 'DistanceFogColorFar', 'HorizonFogColor'), 5: ()},
}


def digest(body):
    return sha256(body).hexdigest()


def light_readback(light, source, stock):
    expected = {f'{group}.{name}' for group, slots in KEEP.items() for names in slots.values() for name in names}
    source_rows = bc3.summary(source)
    if not expected <= bc3.summary(stock).keys() or bc3.summary(light) != {k: source_rows[k] for k in expected}:
        raise ValueError('Regional light lost a source curve, base value or native counterpart')


def bind_light(body, area, selector):
    """BC's writer appends to an empty selector. Preserve any previously shared Paldea string."""
    reader = _Reader(memoryview(body), _Budget())
    rows = [reader.table(at).child(0, required=True) for at in reader.root.vector(0, 256, required=True)]
    row, = [r for r in rows if bc.text_at(r, 0) == area]
    if reader.unpack('I', row.pointer(17, required=True)):
        if bc.text_at(row, 17) not in (bc.LIGHT, bc3.LIGHT):
            raise ValueError('Unexpected existing regional light selector')
        temp = bytearray(body)
        temp.extend(bytes(-len(temp) % 4))
        at = row.field(17, 4, required=True)
        pack_into('<I', temp, at, len(temp) - at)
        temp.extend(bytes(8))
        body = bytes(temp)
    with patch.object(bc, 'LIGHT', selector):
        return bc.registry_with_light(body, area)


def lighting(area):
    family = area[:6] + 'v'
    if len(area) != 7 or family not in REGIONS:
        raise ValueError(f'Expected a Kitakami or Terarium area, got {area}')
    n = REGIONS[family]
    stems = [f'world/data/field/area_su{n}/field_{kind}_area_su{n}/field_{kind}_area_su{n}_array'
             for kind in ('main', 'sub')]
    inputs = bc.get_sources([MANAGER, *(stem + ext for stem in stems for ext in ('.bin', '.bfbs'))])
    tables = []
    for stem in stems:
        schema = stem + '.bfbs'
        if schema.encode() not in inputs[MANAGER][1]:
            raise ValueError(f'Field manager does not reference {schema}')
        rows = Schema(inputs[schema][1]).decode(inputs[stem + '.bin'][1])['values']
        tables.append({r['name']: [r['areaInfo'][f'lightFile_p{i}'] for i in (1, 2, 3)] for r in rows})
    main, sub = tables
    selectors = set(tuple(v) for v in main.values())
    if len(selectors) != 1:
        raise ValueError(f'Regional outdoor light selectors need separate biome profiles: {main}')
    (source, p2, p3), = selectors
    if source != f'fel_su{n}_master' or p2 or p3:
        raise ValueError(f'Unexpected outdoor lighting stack: {selectors}')
    path = f'env/fel/{source}/{source}.trlgt'
    inputs.update(bc.get_sources([path]))
    body = inputs[path][1]
    with Game('za') as game:
        stock = game.read_required(bc.ZA_MASTER)
    with patch.object(bc3, 'KEEP', KEEP), patch.object(bc3, 'readback', light_readback):
        light = bc3.project(body, stock)
    selector = f'env_dn_su{n}'
    logical = f'light/env/{selector}/{selector}.trlgt'
    return logical, light, dict(selector=selector, regional_source=path, areas=main, subareas=sub,
                               sources={p: digest(v[1]) for p, v in inputs.items()}, za_master=digest(stock),
                               rows=sorted(bc3.summary(light)), sha256=digest(light))


def material(body):
    """Use the dome's Unlit permutation for its jewel frame and W4V's two Water integer values."""
    reader = _Reader(memoryview(body), _Budget())
    rows = [reader.table(a) for a in reader.root.vector(1, 64)]

    def shader(row):
        return bc.text_at(reader.table(row.vector(1, 1)[0]), 0)

    def albedo(row):
        textures = [reader.table(a) for a in row.vector(2, 64)]
        texture, = [t for t in textures if bc.text_at(t, 0) == 'BaseColorMap']
        return texture

    jewel, = [r for r in rows if shader(r) == 'BGJewel']
    unlit = next(r for r in rows if shader(r) == 'Unlit')
    water = [r for r in rows if shader(r) == 'Water']
    if len(water) != 3 or len(unlit.vector(2, 64)) != 1:
        raise ValueError('Changed Terarium material layout')
    # Append vectors and an intact copy of the source tables. Their internal relative pointers
    # remain valid, and editing the copied Unlit row leaves the original crystal untouched.
    buf = scene._Buf()
    buf.b = bytearray(body)
    buf.pad(4)
    vectors = []
    for row in water:
        ints = row.vector(9, 64)
        buf.patch(row.field(9, 4, required=True), len(buf.b))
        buf.b += pack('<I', len(ints) + 1)
        vectors.append((len(buf.b), ints))
        buf.b += bytes(4 * (len(ints) + 1))
    buf.pad(8)
    copy = len(buf.b)
    buf.b.extend(body)
    vec = reader.root.pointer(1, required=True)
    buf.patch(vec + 4 + 4 * rows.index(jewel), copy + unlit.at)
    buf.patch(copy + unlit.field(0, 4), buf.string(bc.text_at(jewel, 0)))
    buf.patch(copy + albedo(unlit).field(1, 4), buf.string(bc.text_at(albedo(jewel), 1)))
    plane, fix = buf.table([(0, 'off', None)])
    buf.patch(fix[0][0], buf.string('ReflectionPlaneHeightId'))  # slot 1 defaults to zero
    for vector, ints in vectors:
        params = {bc.text_at(reader.table(i), 0): reader.table(i) for i in ints}
        if 'ReflectionPlaneHeightId' in params:
            raise ValueError('Unexpected source Water reflection plane')
        pack_into('<i', buf.b, copy + params['CategoryLabel'].field(1, 4, required=True), 0)
        for k, target in enumerate([*(copy + i for i in ints), plane]):
            buf.patch(vector + 4 * k, target)
    result = bytes(buf.b)
    reader = _Reader(memoryview(result), _Budget())
    for old, at in zip(rows, reader.root.vector(1, 64), strict=True):
        row = reader.table(at)
        if bc.text_at(old, 0) != bc.text_at(row, 0) or bc.text_at(albedo(row), 1) != bc.text_at(albedo(old), 1):
            raise ValueError('Dome material name or colour texture changed')
        if shader(row) != ('Unlit' if old.at == jewel.at else shader(old)):
            raise ValueError('Dome shader readback failed')
        if shader(row) == 'Water':
            ints = {bc.text_at(reader.table(i), 0): reader.table(i).scalar(1, 'i') for i in row.vector(9, 64)}
            if (ints['ReflectionPlaneHeightId'], ints['CategoryLabel']) != (0, 0):
                raise ValueError('Dome Water readback failed')
    return result


def centrepiece():
    import W4_area_scene as builder
    import W4_city as city
    import W4V_layers as layers
    import W6C_scene as obj
    from W4_area_import import PATH_EXTENSIONS
    if city.MODE_COL != 'za' or not city.DETACH or not {'.tracr', '.tracm', '.tranm'} <= PATH_EXTENSIONS:
        raise ValueError('Dome requires W4_PLACE_COL=za and W4_ANIM_COMPANIONS=1 with clips')
    source = az.resolve([RESIDENT])[RESIDENT]
    roots = scene.parse(source)['objects']
    donor = next(o for o in roots if o['type'] == 'trinity_SceneObject' and len(obj.name(o)) > 8
                 and obj.srt_offsets(o) and None not in obj.srt_offsets(o))
    selected = []
    for index, template in enumerate(roots):
        if template['type'] != 'trinity_ObjectTemplate' or not obj.name(template).startswith(DOME):
            continue
        root = az.unwrap(template, donor, index)
        if obj.pose(root) != obj.pose(template) or az.kinds(root) != az.TEMPLATE_KEEP | {'trinity_SceneObject'}:
            raise ValueError('Dome unwrap lost pose, animation, model or collision')
        selected.append(dict(part='dnd', scene=RESIDENT, obj=root, colliders=az.collider_refs(root)))
    if not selected:
        raise ValueError('Missing resident Terarium centrepiece')
    with patch.object(city, 'scene_donors'):
        az.install_donors(selected)
        built = builder.build(['21_01'], area='p1_pdnd', part=True, sky=False, terrain=False, scenes=('w4z:dnd',))
    col = built['place_collision']
    if (built['place_roots'] != len(selected) or not built['colliders'] or col['failures']
            or col['skipped_source_faces'] or col['refused_single_faces']):
        raise ValueError(f'Incomplete converted dome collision: {col}')
    files = dict(built['render_files'])
    for path, body in list(files.items()):
        if path.endswith('.trmtr'):
            files[path] = material(body)
    models = [p for r in selected for p in az.refs_of(r['obj'], '.trmdl')]
    meshes = set()
    for path in models:
        for name in az.strings(files[path]):
            if name.endswith('.trmsh'):
                mesh = str(PurePosixPath(path).parent / name)
                if mesh not in files or mesh[:-6] + '.trmbf' not in files:
                    raise ValueError(f'Incomplete dome mesh/buffer pair: {mesh}')
                meshes.add(mesh)
    if len(meshes) < 3 or not any(p.endswith('.tranm') for p in files):
        raise ValueError('Dome LOD or loop animation missing')
    files.update({p: b for p, b, _ in built['colliders']})
    logical, numbered, link = layers.resident_names('p1_db2v', 'p1_pdnd')
    files[logical] = files[numbered] = built['scene']
    return files, dict(source=RESIDENT, source_sha256=digest(source), root_link=link, models=models,
                       meshes=sorted(meshes), render_files=len(built['render_files']), collision=col,
                       poses=[obj.pose(r['obj']) for r in selected])
