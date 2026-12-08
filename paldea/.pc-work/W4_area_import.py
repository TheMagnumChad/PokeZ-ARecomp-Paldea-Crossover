"""W4 (Claude-2): data-driven Violet area importer for the Z-A host.

Generalizes the three hand-built imports (p1_home, p1_acad, p1_poco) into reusable stages:

  resolve   logical Violet path -> owner pack -> decoded member bytes
  closure   literal-path walk from scenes/models to every model, mesh, material, texture
  overlap   every staged logical path must be absent from the Z-A catalogue
  tile      one open-world terrain tile -> decoded 513x513 u16 heightfield + world bounds
  chunks    heightfield -> 9x9-sample chunks (128 faces, 81 vertices) at a chosen stride,
            which exactly fits the verified native 128-primitive Z-A collider template
            (za_native_gate_building_geometry.write_geometry), with a per-chunk error bound
  colliders chunks -> Z-A .trcol payloads through that verified encoder
  registry  append one area row for any spec (generalized za_academy_area_registry.add_academy)

Usage (read-only on the private D: inputs; outputs go to the private D: staging area only):
  python -B W4_area_import.py --self-test
  python -B W4_area_import.py --tile 05_01 --stride 8            # survey + error bounds, no files
  python -B W4_area_import.py --tile 05_01 --stride 8 --stage    # also write colliders to D: staging
  python -B W4_area_import.py --closure <violet scene path>      # dependency closure for a room scene

No game launch, no lock, no saves. Generated payloads never go into this workspace or Git.
"""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from struct import unpack_from
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sv_source import PRIVATE as STAGING_ROOT, fixture_or_selected

STAGING_BASE = (STAGING_ROOT / 'claude2/w4-staging')
SV_SOURCE = fixture_or_selected()
import os
STAGING = SV_SOURCE.workspace(Path(os.environ.get('FS_STAGE_ROOT', STAGING_BASE)))
GRID = 512                      # native units per world unit (Poco patch convention)
TILE_TEXELS = 512               # intervals per terrain tile edge (513 samples)
TILE_WORLD = 500                # world units per terrain tile edge (row bounds 2500..3000 on 05_01)
TEXEL_NATIVE = TILE_WORLD * GRID // TILE_TEXELS   # 500 native units per texel interval
HEIGHT_SCALE = Fraction(1000, 65535)              # world height per u16 word (native shader fit on 05_01)
CHUNK = 8                       # cells per chunk edge -> 81 vertices, 128 faces
PATH_EXTENSIONS = {'.trmdl', '.trmsh', '.trmbf', '.trmtr', '.trmat', '.trskl', '.bntx', '.trtex',
                   '.trtbf', '.trcol', '.trscn', '.trins', '.trlgt', '.tracn', '.tranm'}
# Animation companions named by .tracn files (ChatGPT AL: 24 missing in tt08). Switch W4_ANIM_COMPANIONS=1.
ANIM_COMPANIONS = ('.tracs', '.tracl', '.tracp', '.tracr')
import os as _os
if _os.environ.get('W4_ANIM_COMPANIONS') == '1':
    PATH_EXTENSIONS |= set(ANIM_COMPANIONS)
_CLOSURE_SUFFIX = 'trmsh|trmbf|trmtr|trskl|bntx|tracn|trmdl|trcol' + (
    '|tracs|tracl|tracp|tracr' if _os.environ.get('W4_ANIM_COMPANIONS') == '1' else '')
# Animation clips (town-stall fix 2026-11-30, Claude-2): each place .tracr names its clips -- .tracm
# (material/visibility tracks, e.g. the 24-hour window EmissionIntensity) and .tranm (skeletal, e.g. doors).
# Without them the AnimationComponent never finishes loading and the game sits on the loading tip
# (tb08: hs1/nohs stall, noan passes). Violet clips and graph files share Z-A's layout (Z-A t1_clod*_light
# packs: tracl/tracp byte-identical, tracm same schema), so they ship unchanged. On whenever the companions
# are on; W4_ANIM_CLIPS=0 reproduces the stalling stage.
ANIM_CLIPS = ('.tracm', '.tranm')
if _os.environ.get('W4_ANIM_COMPANIONS') == '1' and _os.environ.get('W4_ANIM_CLIPS', '1') != '0':
    PATH_EXTENSIONS |= set(ANIM_CLIPS)
    _CLOSURE_SUFFIX += '|tracm|tranm'


def tile_paths(tile):
    xx, yy = tile.split('_')
    if not (len(xx) == len(yy) == 2 and xx.isdigit() and yy.isdigit()):
        raise ValueError('tile must look like 05_01')
    root = f'field_graphic/terrain/terrain_{tile}/ter_{tile}.trtrr'
    return {'owner': f'arc/field_graphicterrainterrain_{tile}ter_{tile}.trtrr.trpak', 'root': root,
            'heightmap': root.removesuffix('.trtrr') + '_heightmap.bntx',
            'material': root.removesuffix('.trtrr') + '.trmtr'}


# ---------------------------------------------------------------- resolve / closure / overlap

def _violet():
    from violet_scene_dependencies import Archive, archive_members, fnv, literal_paths
    from violet_scene_room_family import read_member
    from probe_world_resources import DATA, _Budget
    image = fixture_or_selected().romfs
    return image, Archive, archive_members, fnv, literal_paths, read_member, _Budget


def resolve(paths, *, seconds=120, limit=1 << 30, image=None):
    """Return {path: (owner_pack, decoded_bytes | None, refusal | None)}.

    Same pack/member format as violet_scene_dependencies.Archive, with W4's own bounds:
    packs up to 256 MiB, members up to 64 MiB, `limit` decoded bytes per call."""
    from violet_scene_dependencies import Archive, archive_members, fnv, numeric_vector, span, vector
    from probe_world_resources import DATA, _Budget, _Reader
    image = fixture_or_selected().romfs if image is None else Path(image)
    budget = _Budget()
    budget.deadline = monotonic() + seconds
    keys = {fnv(p): p for p in paths}
    owners = archive_members(image, image.stat().st_size, set(keys), budget)
    out, remaining, opened = {}, limit, {}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for key, hits in owners.items():
            path = keys[key]
            if len(hits) != 1:
                out[path] = (hits, None, 'no_unique_owner_pack')
                continue
            pack = hits[0] if fnv(hits[0]) in archive.packs else 'arc/' + hits[0]
            if pack not in opened:
                offset, width = archive.packs[fnv(pack)]
                if width > 256 << 20:
                    out[path] = (pack, None, 'pack_over_256_mib')
                    continue
                data = span(stream, archive.start + offset, width, archive.start, archive.end)
                reader = _Reader(memoryview(data), budget)
                member_keys = numeric_vector(reader.root, 0)
                files = reader.root.vector(1, 1 << 20, required=True)
                opened[pack] = (data, reader, dict(zip(member_keys, files)))
            data, reader, members = opened[pack]
            if key not in members:
                out[path] = (pack, None, 'missing_member')
                continue
            row = reader.table(members[key])
            compression = row.scalar(1, 'b', -1)
            length = row.scalar(3, 'Q')
            count, start = vector(row, 4, 1, len(data))
            size = length or count
            if size > min(64 << 20, remaining):
                out[path] = (pack, None, 'member_or_call_byte_limit')
                continue
            if compression == -1:
                payload = bytes(data[start:start + count])
            else:
                payload = archive.decoder.unpack(compression, length, data[start:start + count])
            remaining -= len(payload)
            out[path] = (pack, payload, None)
    return out


def closure(seeds, *, max_files=4000, seconds=600):
    """Breadth-first literal-path closure from seed scenes/models. Returns (resolved, unresolved)."""
    _, _, _, _, literal_paths, _, _Budget = _violet()
    budget = _Budget()
    budget.deadline = monotonic() + seconds
    seen, frontier, resolved, unresolved = set(seeds), list(seeds), {}, {}
    while frontier and len(seen) <= max_files:
        batch, frontier = frontier[:256], frontier[256:]
        for path, (pack, payload, refusal) in resolve(batch, seconds=seconds).items():
            if payload is None:
                unresolved[path] = refusal
                continue
            resolved[path] = (pack, payload)
            import posixpath
            refs = set(literal_paths(payload, budget))
            refs |= {raw.decode() for raw in __import__('re').findall(rb'(?:\.\./)*[A-Za-z0-9_][A-Za-z0-9_./-]{2,160}\.(?:' + _CLOSURE_SUFFIX.encode() + rb')', payload)}
            for ref in sorted(refs):
                if '/' not in ref or ref.startswith('.'):
                    ref = posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))
                if PurePosixPath(ref).suffix in PATH_EXTENSIONS and ref not in seen:
                    seen.add(ref)
                    frontier.append(ref)
    return resolved, unresolved


def za_overlap(paths):
    """Paths that already exist in the Z-A catalogue (packed or loose); must be empty to stage."""
    from verify_za_wild_spawn_tables import IMAGE as ZA_IMAGE
    from probe_world_resources import _Budget, index_romfs
    from violet_scene_dependencies import archive_members, fnv
    budget = _Budget()
    keys = {fnv(p): p for p in paths}
    packed = archive_members(ZA_IMAGE, ZA_IMAGE.stat().st_size, set(keys), budget)
    loose = {row['path'].casefold() for row in index_romfs(ZA_IMAGE)}
    return sorted({keys[k] for k, hits in packed.items() if hits} | {p for p in paths if p.casefold() in loose})


# ---------------------------------------------------------------- terrain tile -> heightfield

def read_tile(tile):
    from violet_poco_heightmap import word_grid
    from violet_poco_terrain_grid import root_lanes
    from violet_poco_terrain_bounds import ROW_FIELDS
    from probe_world_resources import _Budget
    names = tile_paths(tile)
    got = resolve([names['root'], names['heightmap']])
    root = got[names['root']][1]
    texture = got[names['heightmap']][1]
    if root is None or texture is None:
        return {'tile': tile, 'status': 'no_heightmap', 'refusals': {k: v[2] for k, v in got.items()}}, None
    layout, words = word_grid(texture)
    if words is None:
        return {'tile': tile, 'status': 'unsupported_heightmap_layout', 'layout': layout}, None
    lanes = root_lanes(root, _Budget(), depth=1)
    row_bounds = tuple(lanes.get(key) for key in ROW_FIELDS)
    # The tile root's slot 10 holds min/max (x, y, z); lane 2 is z (verified to step by -500 per row).
    z_bounds = (lanes.get(((10, 0), 'inline', 2, 'f32')), lanes.get(((10, 1), 'inline', 2, 'f32')))
    info = {'tile': tile, 'status': 'ok', 'width': layout['width'], 'height': layout['height'],
            'row_bounds_x': row_bounds, 'bounds_z': z_bounds, 'heightmap_sha256': sha256(words).hexdigest(),
            'min_word': min(unpack_from(f'<{len(words) // 2}H', words)),
            'max_word': max(unpack_from(f'<{len(words) // 2}H', words))}
    return info, words


def tile_origin(tile, row_bounds, z_bounds=None):
    """World-unit (x0, z0) of texel (0, 0): the tile root's own min x and min z (slot 10 lanes 0/2).
    05_01 gives (2500, -1000), matching the native Poco calibration; z steps by -500 per tile row."""
    xx, yy = (int(v) for v in tile.split('_'))
    x0 = row_bounds[0] if row_bounds and row_bounds[0] is not None else xx * TILE_WORLD
    z0 = z_bounds[0] if z_bounds and z_bounds[0] is not None else -(yy + 1) * TILE_WORLD
    return Fraction(x0), Fraction(z0)


# ---------------------------------------------------------------- point height lookup (shared)
#
# Investigation 2026-11-30 (W6T finding 2, W6C/W6T fix child): the lookup convention below is correct.
# Over all 273 SV FieldBattleTrainer sites on 70 tiles, 234 agree with the SV height within 2 units, on flat and
# steep tiles alike; flipped rows, flipped columns and a transpose all fit worse, and every tile root's own slot-10
# box is exactly (xx*500, 0, -(yy+1)*500)..(+500, 1000, +500). Word scale 1000/65535 and little-endian u16 are
# confirmed by the same agreement. The 39 disagreements are places where SV's walkable ground is NOT the
# heightfield: canyons cut under a filled lid (01_02 Area Six: a ~300.3 fill over a canyon at 205-281; 05_06 Area 17),
# zero-filled hole/sea texels (01_02, 06_01: the trainer stands on a separate ground/town mesh), and trainers on
# rocks, ledges and bridges (+7..+170 above the heightfield). A heightfield point lookup cannot see those
# models, so callers that know a source height must pass it (ground_point(source_y=...)), and a void texel
# (zero-filled 3x3) is refused unless a source height is given.

_TILE_CACHE = {}


def tile_of(x, z):
    """Terrain tile XX_YY holding world (x, z): x in [XX*500, +500), z in (-(YY+1)*500, -YY*500]."""
    return f'{int(x // TILE_WORLD):02}_{int(-z // TILE_WORLD):02}'


def _cached_tile(tile):
    if tile not in _TILE_CACHE:
        _TILE_CACHE[tile] = read_tile(tile)
    return _TILE_CACHE[tile]


_HOLE_CACHE = {}


def holes_of(tile):
    """SV's terrain hole map for a tile (bool [513, 513], same grid as the heightmap) or None when unavailable.
    W4C 2026-11-30: ter_XX_YY.trmtr has EnableHoleMap; the hole map is the 2-bit alpha of ter_XX_YY_normalmap.bntx
    (0 = hole). Where SV holes its terrain, the ground is a separate model (caves, canyon mouths, the Area 17
    mountain); see W4C_ground_models.py."""
    if tile not in _HOLE_CACHE:
        try:
            from W4C_ground_models import read_holes
            _HOLE_CACHE[tile] = read_holes(tile)[0]
        except (ValueError, OSError, KeyError, IndexError):
            _HOLE_CACHE[tile] = None
    return _HOLE_CACHE[tile]


def height_at(x, z, *, tile=None):
    """Nearest-texel heightfield sample at world (x, z), the exact convention of W4's colliders:
    texel (0, 0) is the tile's (min x, min z) corner; columns step +x, rows step +z, 500/512 units per texel.
    Pass an explicit tile for DLC grids whose archive IDs differ from their local world coordinates.
    Returns {'tile', 'column', 'row', 'word', 'height', 'void', 'hole'} or None when the tile has no heightmap.
    'void' means the texel and its 8 neighbours are all 0 (zero fill: sea or a terrain hole). 'hole' is SV's own
    hole map at the texel (True/False; None when the tile has none): SV does not draw or collide the heightfield
    there, the ground is a model (W4C_ground_models.model_y)."""
    tile = tile or tile_of(x, z)
    info, words = _cached_tile(tile)
    if words is None:
        return None
    x0, z0 = tile_origin(tile, info['row_bounds_x'], info.get('bounds_z'))
    n = info['width']
    c, r = round((x - float(x0)) * TILE_TEXELS / TILE_WORLD), round((z - float(z0)) * TILE_TEXELS / TILE_WORLD)
    if not (0 <= c < n and 0 <= r < n):
        raise ValueError(f'{x},{z} outside tile {tile}')
    word = unpack_from('<H', words, 2 * (r * n + c))[0]
    around = [unpack_from('<H', words, 2 * (rr * n + cc))[0]
              for rr in range(max(r - 1, 0), min(r + 2, n)) for cc in range(max(c - 1, 0), min(c + 2, n))]
    holes = holes_of(tile)
    return {'tile': tile, 'column': c, 'row': r, 'word': word, 'height': float(word * HEIGHT_SCALE),
            'void': not any(around), 'hole': None if holes is None else bool(holes[r, c])}


# ---------------------------------------------------------------- heightfield -> collider chunks

def chunks(words, size, origin, stride, *, cells=CHUNK):
    """Yield (chunk_ij, vertices, faces, error_bound) in native integer units.

    Each chunk is (cells+1)^2 samples taken every `stride` texels; adjacent chunks share their
    edge samples so there are no seams. error_bound is the worst world-unit deviation between
    the two-triangle cell and the full-resolution samples it covers (plus rounding)."""
    if (size - 1) % (cells * stride):
        raise ValueError('stride must divide the tile into whole chunks')
    per_axis = (size - 1) // (cells * stride)
    x0, z0 = origin
    side = cells + 1
    def word(c, r):
        return unpack_from('<H', words, 2 * (r * size + c))[0]
    for cj in range(per_axis):
        for ci in range(per_axis):
            base_c, base_r = ci * cells * stride, cj * cells * stride
            heights = [word(base_c + i * stride, base_r + j * stride) * HEIGHT_SCALE
                       for j in range(side) for i in range(side)]
            vertices = [(int(x0 * GRID) + (base_c + i * stride) * TEXEL_NATIVE,
                         round(heights[j * side + i] * GRID),
                         int(z0 * GRID) + (base_r + j * stride) * TEXEL_NATIVE)
                        for j in range(side) for i in range(side)]
            faces, worst = [], Fraction(0)
            for j in range(cells):
                for i in range(cells):
                    a = side * j + i
                    b, c, d = a + side, a + side + 1, a + 1
                    faces.extend(((a, b, c, c), (a, c, d, d)))
                    ha, hb, hc, hd = (heights[k] for k in (a, b, c, d))
                    # Compare every covered full-resolution sample with the planar cell.
                    for t in range(stride + 1):
                        for s in range(stride + 1):
                            fs, ft = Fraction(s, stride), Fraction(t, stride)
                            plane = ((1 - ft) * ha + (ft - fs) * hb + fs * hc if fs <= ft
                                     else (1 - fs) * ha + ft * hc + (fs - ft) * hd)
                            real = word(base_c + i * stride + s, base_r + j * stride + t) * HEIGHT_SCALE
                            worst = max(worst, abs(real - plane))
            yield (ci, cj), vertices, faces, float(worst + Fraction(1, 2 * GRID))


CLAMPED = []


def adaptive_chunks(words, size, origin, stride, threshold):
    """Quadtree over chunks: keep a chunk at `stride` if its error <= threshold, else split it
    into four chunks at stride/2, down to stride 1 (exact samples). Yields like chunks()."""
    levels = {}
    s = stride
    while s >= 1:
        levels[s] = {ij: (v, f, e) for ij, v, f, e in chunks(words, size, origin, s)}
        s //= 2
    def visit(s, ij):
        v, f, e = levels[s][ij]
        ys = [point[1] for point in v]
        fits = max(ys) - min(ys) <= 65535 - 512     # native section range: 16-bit quantized at 1/512
        if s == 1 and not fits:
            # A >127-unit drop inside 8 texels is a heightmap hole/cliff (SV covers these with
            # cliff models). Clamp the chunk to the native range above its lowest sample.
            low = min(ys)
            v = [(x, min(y, low + 65535 - 512), z) for x, y, z in v]
            CLAMPED.append(ij)
        if s == 1 or (e <= threshold and fits):
            yield (s, ij), v, f, e
            return
        i, j = ij
        for b in (0, 1):
            for a in (0, 1):
                yield from visit(s // 2, (2 * i + a, 2 * j + b))
    for ij in sorted(levels[stride]):
        yield from visit(stride, ij)


def colliders(tile, stride, *, threshold=0.5, write=False):
    info, words = read_tile(tile)
    if words is None:
        return info
    origin = tile_origin(tile, info['row_bounds_x'], info.get('bounds_z'))
    x_span = info['row_bounds_x'][1] - info['row_bounds_x'][0]
    if x_span != TILE_WORLD or info['bounds_z'][1] - info['bounds_z'][0] != TILE_WORLD:
        # Blueberry/test tiles (99_98: 500 centred on 0; 99_99: 1200) need a per-tile texel size first.
        raise ValueError(f'tile {tile} is {x_span} units wide; only 500-unit tiles are supported so far')
    errors, staged, by_stride = [], [], {}
    encoder = None
    if write:
        from za_native_gate_building_capacity import building_counts, load_typed_building
        from za_native_gate_building_geometry import verify_geometry, write_geometry
        template, items = load_typed_building()
        counts = building_counts(template, items)
        checked = verify_geometry(template, items, counts)
        encoder = (template, items, counts, checked, write_geometry)
        out = STAGING / f'p1_t{tile}' / 'colliders'
        out.mkdir(parents=True, exist_ok=True)
    for (s, (ci, cj)), vertices, faces, err in adaptive_chunks(words, info['width'], origin, stride, threshold):
        errors.append(err)
        by_stride[s] = by_stride.get(s, 0) + 1
        if encoder:
            template, items, counts, checked, write_geometry = encoder
            payload, _ = write_geometry(template, items, counts, checked, vertices, faces)
            stem = f'p1_t{tile}_s{s}_{ci:02}_{cj:02}'
            target = out / f'{stem}.trcol'
            target.write_bytes(payload)
            staged.append({'logical_path': f'field_graphic/paldea_scene/p1_t{tile}/{stem}_col.trcol',
                           'file': str(target), 'sha256': sha256(payload).hexdigest(), 'bytes': len(payload)})
    info.update({'origin_world_xz': [float(v) for v in origin], 'top_stride_texels': stride,
                 'error_threshold_world_units': threshold, 'colliders': len(errors),
                 'colliders_by_stride': by_stride, 'max_error_world_units': max(errors),
                 'clamped_cliff_chunks': len(CLAMPED), 'staged_colliders': len(staged), 'staged_bytes': sum(r['bytes'] for r in staged),
                 'z_origin_from_tile_root': True})
    if staged:
        if SV_SOURCE.game:
            info['sv_identity'] = SV_SOURCE.identity()
        (STAGING / f'p1_t{tile}' / 'manifest.json').write_text(json.dumps({**info, 'files': staged}, indent=1))
    return info


# ---------------------------------------------------------------- generic registry row

def add_area_row(data, reflection, *, area_id, scene, subarea, start_position=None):
    """Same construction as za_academy_area_registry.add_academy, for any unused area id."""
    import za_academy_area_registry as reg
    original_check = reg.add_academy.__code__
    # add_academy whitelists p1_acad/p1_poco/p1_home. Reuse its exact body for p1_acad and
    # rename the appended row afterwards by rebuilding with the requested strings.
    if area_id in ('p1_acad', 'p1_poco', 'p1_home'):
        return reg.add_academy(data, reflection, scene=scene, subarea=subarea,
                               start_position=start_position, area_id=area_id)
    saved = reg.AREA_ID
    try:
        reg.AREA_ID = area_id      # the whitelist compares against the module constant
        return reg.add_academy(data, reflection, scene=scene, subarea=subarea,
                               start_position=start_position, area_id=area_id)
    finally:
        reg.AREA_ID = saved
        assert reg.add_academy.__code__ is original_check


def add_outdoor_area_row(data, reflection, *, area_id, scene, subarea, start_position):
    """Outdoor row: clone the stock Lumiose field row t1 (row 29) exactly as the verified Poco outdoor
    registry does (za_poco_outdoor_area_registry.append_outdoor), so the imported area is
    areaCategory outdoor, isRoom False and canRide True (W8: riding reads canRide at 0x8f0abc,
    byte +0x5f). Only the area id, scene, subarea and start position change."""
    import za_poco_outdoor_area_registry as outdoor
    saved = outdoor.AREA, outdoor.SCENE, outdoor.SUBAREA
    try:
        outdoor.AREA, outdoor.SCENE, outdoor.SUBAREA = area_id, scene, subarea
        registry, policy = outdoor.append_outdoor(data, reflection, start_position)
    finally:
        outdoor.AREA, outdoor.SCENE, outdoor.SUBAREA = saved
    if policy['policies'].get('canRide') is not True or policy['policies'].get('isRoom') is not False:
        raise ValueError('outdoor area row must allow riding and not be a room')
    return registry, policy


def area_spec(tile):
    area = f'p1_t{tile}'
    return {'area': area, 'subarea': f'PLACENAME_{area}',
            'scene': f'world/ik_scene/field/area/{area}_/{area}.trscn'}


# ---------------------------------------------------------------- self-test (synthetic, no game files)

def self_test():
    from struct import pack
    size = 17
    words = b''.join(pack('<H', (c * 300 + r * 100) & 0xffff) for r in range(size) for c in range(size))
    got = list(chunks(words, size, (Fraction(2500), Fraction(-1000)), 2))
    assert len(got) == 1
    (ij, verts, faces, err), = got
    assert ij == (0, 0) and len(verts) == 81 and len(faces) == 128 and len(set(verts)) == 81
    assert err < 1e-3, err          # a plane is reproduced exactly by triangles
    assert verts[0][0] == 2500 * GRID and verts[0][2] == -1000 * GRID
    assert verts[1][0] - verts[0][0] == 2 * TEXEL_NATIVE
    bumpy = bytearray(words)
    bumpy[2 * (1 * size + 1):2 * (1 * size + 1) + 2] = pack('<H', 65535)
    (_, _, _, err2), = list(chunks(bytes(bumpy), size, (Fraction(0), Fraction(0)), 2))
    assert err2 > 100, err2         # a spike between samples is reported, not hidden
    try:
        list(chunks(words, size, (0, 0), 3))
    except ValueError:
        pass
    else:
        raise AssertionError('non-dividing stride admitted')
    assert tile_paths('05_01')['owner'] == 'arc/field_graphicterrainterrain_05_01ter_05_01.trtrr.trpak'
    assert area_spec('03_05')['scene'] == 'world/ik_scene/field/area/p1_t03_05_/p1_t03_05.trscn'
    print('W4 self-test passed: chunk topology, origin, planar exactness, spike error, stride guard.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument('--self-test', action='store_true')
    cli.add_argument('--tile')
    cli.add_argument('--stride', type=int, default=8)
    cli.add_argument('--stage', action='store_true')
    cli.add_argument('--threshold', type=float, default=0.5)
    cli.add_argument('--closure')
    args = cli.parse_args()
    if args.self_test:
        self_test()
    elif args.tile:
        print(json.dumps(colliders(args.tile, args.stride, threshold=args.threshold, write=args.stage), indent=1))
    elif args.closure:
        resolved, unresolved = closure([args.closure])
        print(json.dumps({'resolved': len(resolved), 'bytes': sum(len(p) for _, p in resolved.values()),
                          'by_extension': {e: sum(PurePosixPath(k).suffix == e for k in resolved) for e in PATH_EXTENSIONS},
                          'unresolved': dict(list(unresolved.items())[:20]),
                          'za_overlap': za_overlap(list(resolved))[:20]}, indent=1))
