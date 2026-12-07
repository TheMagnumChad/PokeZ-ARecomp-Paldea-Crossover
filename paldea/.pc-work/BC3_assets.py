"""BC3 (W11): SV-like outdoor light profile for imported Paldea areas, projected from the player's Violet master.

Why (W11_lighting_fix.md): every imported p1_* area row has an empty light selector, like Lumiose's own `t1` row.
Z-A then lights the area with `light/master/master/master.trlgt` alone. Its diffuse ambient
(ProbeMain.DiffuseProbeColor) is blue at every hour: (0.65, 0.75, 1.0) by day and (0.15, 0.35, 0.8) at night.
Lumiose surfaces carry baked GI. Imported terrain has none, so wherever direct sun is weak, the ground takes that
blue ambient and renders navy. bw-grey-on-02 proved the area selector works: the 51,196-byte BC2 profile was read
in full at area load and changed the sky. That profile carried only Sky and Fog. Its Sky group remapped Violet's
white SkyGradationColor0 horizon band (RGB 1,1,1 with alpha 1.2-1.3 as strength) into Z-A's RGB
SkyHorizonColor, which washed the sky out to (253, 253, 253). Ground pixels were identical to the OFF run.

BC3 keeps Z-A's own sky, fog and exposure, and overrides only the rows that tint the ground. Each row is a
per-parameter override layered on master, as Z-A's own partial area profiles such as env_mega_area do:
  ProbeMain  DiffuseProbeColor (Violet: neutral white), DiffuseProbeIntensity (0.5),
             SpecularProbeColor/Intensity/Saturation (Violet: dim, nearly desaturated). Probe textures stay Z-A's.
  dir_0      Color only: Violet's sun/moon hue curve. dir_0.Intensity is not overridden, so the stepped Z-A
             master curve (0.5 night, 2.8 morning, 3.8 day, 3.7 evening) keeps Z-A exposure.
  Global     CbCrScale: Violet's saturation curve.
Biomes: Violet lights all 27 mainland provinces with master. Two provinces add their own profile: a_w10 uses
fel_a_w10, and a_w17/19/20/21 use fel_a_w19. Both carry only terrain-splat Fresnel, which Z-A's
GroundVertexBlend3MT cannot use. One profile therefore serves every p1_* area, and BC weather supplies the
desert and snow differences. Read-only on game inputs. Output goes to private D: staging.
"""

from hashlib import sha256
from struct import pack_into, unpack_from

import BC_assets as bc2
from BC_assets import MASTER, ZA_MASTER, get_sources, text_at
from probe_world_resources import _Budget, _Reader

LIGHT = 'env_bc_wrld3'
LIGHT_PATH = f'light/env/{LIGHT}/{LIGHT}.trlgt'
# group -> {slot -> names kept}; slot 3 = float rows, 4 = colour rows, 5 = textures (emptied: Z-A probes stay)
KEEP = {
    'Global': {3: ('CbCrScale',), 4: (), 5: ()},
    'ProbeMain': {3: ('DiffuseProbeIntensity', 'SpecularProbeIntensity', 'SpecularProbeSaturation'),
                  4: ('DiffuseProbeColor', 'SpecularProbeColor'), 5: ()},
    'dir_0': {3: (), 4: ('Color',), 5: ()},
}
WIDTH = {3: 1, 4: 4}


def _groups(reader):
    return {text_at(reader.table(at), 0): reader.table(at) for at in reader.root.vector(1, 512)}


def _rows(reader, group, slot):
    return {text_at(reader.table(at), 0): reader.table(at) for at in group.vector(slot, 512)}


def _keys(reader, row, width):
    curve = row.child(2)
    if curve is None:
        return []
    channels = [curve] if width == 1 else [curve.child(i) for i in range(width)]
    out = []
    for channel in channels:
        points = [reader.table(at) for at in channel.vector(0, 64)] if channel is not None else []
        out.append([(p.scalar(0, 'f'), p.scalar(1, 'f')) for p in points])
    return out if any(out) else []


def _base(body, row, width):
    at = row.field(1, 4 * width)
    return None if at is None else unpack_from('<' + 'f' * width, body, at)


def project(body, stock):
    """Violet master bytes + Z-A master bytes -> BC3 profile bytes. In-place vector filtering, no value edits."""
    reader = _Reader(memoryview(body), _Budget())
    native = _Reader(memoryview(stock), _Budget())
    groups, native_groups = _groups(reader), _groups(native)
    output = bytearray(body)
    for name, slots in KEEP.items():
        group, zgroup = groups[name], native_groups[name]
        if group.slots != zgroup.slots:
            raise ValueError(f'Violet and Z-A {name} group layouts differ')
        for slot, names in slots.items():
            rows, zrows = _rows(reader, group, slot), _rows(native, zgroup, slot)
            if not set(names) <= set(rows) or not set(names) <= set(zrows):
                raise ValueError(f'{name} slot {slot}: parameter missing on one side: {names}')
            start = group.pointer(slot, required=True)
            if len(names) > unpack_from('<I', output, start)[0]:
                raise ValueError('filtered vector would grow')
            pack_into('<I', output, start, len(names))
            for index, label in enumerate(names):
                at = start + 4 + index * 4
                pack_into('<I', output, at, rows[label].at - at)
    vector = reader.root.pointer(1, required=True)
    if unpack_from('<I', output, vector)[0] < len(KEEP):
        raise ValueError('root group vector would grow')
    pack_into('<I', output, vector, len(KEEP))
    for index, name in enumerate(KEEP):
        at = vector + 4 + 4 * index
        pack_into('<I', output, at, groups[name].at - at)
    result = bytes(output)
    readback(result, body, stock)
    return result


def summary(body):
    """{group.param: {'base', 'keys'}} (or 'texture') for every row reachable from the root."""
    reader = _Reader(memoryview(body), _Budget())
    out = {}
    for name, group in _groups(reader).items():
        for slot in (3, 4, 5):
            for label, row in _rows(reader, group, slot).items():
                out[f'{name}.{label}'] = 'texture' if slot == 5 else {
                    'base': _base(body, row, WIDTH[slot]), 'keys': _keys(reader, row, WIDTH[slot])}
    return out


def readback(result, body, stock):
    got, violet, za = summary(result), summary(body), summary(stock)
    expected = {f'{g}.{n}' for g, slots in KEEP.items() for names in slots.values() for n in names}
    if set(got) != expected:
        raise ValueError(f'BC3 profile rows differ: {sorted(set(got) ^ expected)}')
    if any(got[key] != violet[key] or key not in za for key in got):
        raise ValueError('a BC3 row differs from its Violet source or has no Z-A counterpart')
    white = got['ProbeMain.DiffuseProbeColor']
    if white['keys'] or any(abs(c - 1.0) > 1e-3 for c in white['base'][:3]):
        raise ValueError('Violet diffuse ambient is no longer neutral white; review the BC3 design')
    if 'dir_0.Intensity' in got or any(key.startswith(('Sky.', 'Fog.')) for key in got):
        raise ValueError('BC3 must keep Z-A exposure, sky and fog')
    return got


def registry_with_light(body, area):
    """BC2's registry editor with the BC3 selector (same empty-selector, weather_table_main and readback checks)."""
    old = bc2.LIGHT
    try:
        bc2.LIGHT = LIGHT
        return bc2.registry_with_light(body, area)
    finally:
        bc2.LIGHT = old


def inputs():
    from W9_archive import Game
    body = get_sources([MASTER])[MASTER][1]
    with Game('za') as game:
        stock = game.read(ZA_MASTER)
    if stock is None:
        raise ValueError('The stock Z-A master light is unavailable')
    light = project(body, stock)
    return light, {'violet_master_sha256': sha256(body).hexdigest(), 'za_master_sha256': sha256(stock).hexdigest(),
                   'bc3_light_sha256': sha256(light).hexdigest(), 'bytes': len(light), 'selector': LIGHT,
                   'path': LIGHT_PATH, 'rows': sorted(summary(light))}
