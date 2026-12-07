"""W4V (Claude child, W4 visuals): SV's own distant LOD models ("clods") as the far layer of the streamed worlds.

Violet (read from the player's copy, 2026-11-30):
  * 124 Paldea clod scenes in the l / xl / xxl grid bands: ter_XX_YY_clod_streaming_m (near clods, l band 1870),
    ter_XX_YY_clod_far_streaming_m/_l (xl 3135 / xxl 6110), town_<code>_field_clod(_far)_streaming_m and
    c01_both_01_field_clod(_far) (Mesagoza). 241 models, all one mesh, all shader `Standard`, textures only
    under field_graphic/terrain_clod/, 428,156 triangles in total.
  * Each clod = SceneObject (SRT; translation = the clod's place, e.g. terrain_04_04_clod_004 at
    (2853.1, 189.5, -2377.6)) -> CombineLODEntity {model, position, switch distance + hysteresis (680/620 cliffs,
    500/480 near cliffs), the names of the full-detail objects it stands in for (e.g.
    ter_04_04_streaming_m.objects_un_a_w23_world_cliff01_11)}.
Z-A (format reference: Lumiose's t1_bkNN CombineLODEntity, field/model/t1/t1_clod/*):
  * Different schema: model path, position (0,0,0), draw distance 12000, no stand-in list; the clod models are
    WORLD-SPACE (t1_clod21_1 bounds 119..214 / 99..221 = its city block). The block's ConditionalStreamingGroup
    decides when the full detail is there; the CombineLOD shows the far view.
Port (this module):
  * Bake: vertices (and normals/tangents) transformed by the SceneObject SRT into world space; bounds recomputed.
  * Rehome: model files to field_graphic/p1/<area>_clNNN/<area>_clod_model_NNN.* (the 59-character width of the
    stock CombineLOD model path, so the stock payload is patched in place); textures to field_graphic/p1/<area>_ctx/
    (Violet BNTX unchanged; Standard is a Z-A shader).
  * Placement: one Z-A CombineLODEntity per clod in the streaming block of the tile it stands in for (ter_XX_YY ->
    p1_bkXXYY; towns -> their p1_bpTNN block when the town part is staged); it hides when that block's detail
    (tile part + W4V detail part = SV's own cliffs) streams in. Mesagoza (its own area) and unstaged towns: always-on
    carriers in the area's resident clod scene.
  * Level (W4V_CLOD_LEVEL): Paldea defaults to streamed, with the near and far source groups in separate
    distance windows. The older near, far and both modes remain available for the DLC and visual bisects.

usage: W4V_clod.py --census [area]   light: list families/levels/models/triangles (JSON to stdout)
       W4V_clod.py --check [area]    bake one tile and round-trip via the toolkit FlatBuffer compiler (lead only)
       W4V_clod.py --preview <area> <png> [x z yaw]  static horizon render (LOD ground vs ground + clods)
       W4V_clod.py --build <area>    HEAVY: STAGING/<area>/w4v/clod (slot job via W4V_layers)
"""
from collections import defaultdict
from functools import lru_cache
import json
import os
import posixpath
import re
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import W4V_layers as L

LEVEL = os.environ.get('W4V_CLOD_LEVEL', 'near')
SCENE_RE = re.compile(r'/(?P<fam>(ter_\d\d_\d\d)|(?:town_)?[a-z0-9_]+?_field)_clod(?P<far>_far)?_streaming_(?P<band>[sml])_/')


# ------------------------------------------------------------------ census

def clod_scenes(area):
    reg = L.region(area)
    if reg['tree'] and reg['tree'].is_file():
        d = json.load(open(reg['tree']))
        targets = {s['target'] for v in d.values() for s in (v or {}).get('subscenes', []) if s['target'] and 'clod' in s['target']}
        return sorted(t[:-6] + '_0.trscn' for t in targets)
    fams = [f'ter_{t}' for t in reg['tiles']]
    if area == 'p1_wrld':
        fams += list(place_codes(area)) + ['c01_both_01_field']
    else:
        import W4D_dlc_world as D
        fams += [p['family'] for p in D.REGIONS[area]['places'].values()]
    cands = [f'{reg["unity"]}/{f}_clod{k}_streaming_{b}_/{f}_clod{k}_streaming_{b}_0.trscn'
             for f in fams for k in ('', '_far') for b in ('m', 'l')]
    got = L.violet(cands)
    return sorted(p for p in cands if got.get(p))


@lru_cache(None)
def census(area):
    import W4_scene_write as sw
    from W4V_probe import strings
    from W4V_water import so_srt
    from probe_world_resources import _Budget, _Reader
    paths = clod_scenes(area)
    got = L.violet(paths)
    out = []
    for p in paths:
        m = SCENE_RE.search(p)
        if not m or got.get(p) is None:
            continue
        for o in sw.parse(got[p])['objects']:
            for c in o['children']:
                if c['type'] != 'trinity_CombineLODEntity':
                    continue
                s = strings(c['payload'])
                model = next(x for x in s if x.endswith('.trmdl'))
                stands = [x for x in s if '.' in x and '/' not in x and not x.endswith('EntityT')]
                table = _Reader(memoryview(c['payload']), _Budget()).root
                out.append({'scene': p, 'family': m['fam'], 'level': 'far' if m['far'] else 'near', 'band': m['band'],
                            'model': model, 'srt': so_srt(o['payload']), 'stands_for': stands,
                            'switch': [table.scalar(i, 'f') for i in (4, 5)],
                            'name': next((x for x in strings(o['payload']) if 'clod' in x), '')})
    return out


def selected(area):
    by_fam = defaultdict(list)
    for c in census(area):
        by_fam[c['family']].append(c)
    out = []
    for fam, cs in by_fam.items():
        near = [c for c in cs if c['level'] == 'near']
        far = [c for c in cs if c['level'] == 'far']
        if LEVEL == 'both':
            out += cs
        elif LEVEL == 'far':
            out += far or near
        else:
            covered = {n for c in near for n in c['stands_for']}
            out += near + [c for c in far if not near or not set(c['stands_for']) <= covered]
    return out


def tier_members(entries):
    """Switch proxies only when a complete authored stand-in group can be replaced."""
    near = [i for i, c in entries if c['level'] == 'near']
    far = [i for i, c in entries if c['level'] == 'far']
    names = {i: set(c['stands_for']) for i, c in entries}

    def with_fallback(preferred, alternate):
        covered = set().union(*(names[i] for i in preferred))
        return preferred + [i for i in alternate if not names[i] or not names[i] <= covered]

    return with_fallback(near, far), with_fallback(far, near)


def clod_object(model, band, bands, *ident):
    import W4_scene_write as sw

    obj = L.combine_lod(model, *ident)
    p = obj['payload']
    for slot in (3, 4, 10):
        p = sw.patch_floats(p, slot, (bands[band][1],))
    return dict(obj, payload=p)


def streamed(area, only_tile):
    import numpy as np
    import W4_scene_write as sw
    from W4L_seams import source_bands, tier_group

    reg = L.region(area)
    bands = source_bands()
    by_family = defaultdict(list)
    for i, c in enumerate(census(area)):
        tile = c['family'][4:] if c['family'].startswith('ter_') else L.tile_of(reg, c['srt'][2][0], c['srt'][2][2])
        if only_tile is None or tile == only_tile:
            by_family[c['family']].append((i, c))
    places = staged_places(area)
    codes = place_codes(area)
    files, copies = {}, {}
    plan = {'mode': {'level': 'streamed'}, 'block_objects': {}, 'far_block_objects': {},
            'place_objects': {}, 'far_place_objects': {}, 'root_links': []}
    report = {'clods': 0, 'triangles': 0, 'near': 0, 'far': 0, 'resident_place_families': 0}
    for family, entries in by_family.items():
        near, far = tier_members(entries)
        models = {}
        for i, c in entries:
            f, cp, model, tris, _ = bake(c['model'], c['srt'], i, area)
            files.update(f)
            copies.update(cp)
            band = 'l' if c['level'] == 'near' else ('xxl' if c['band'] == 'l' else 'xl')
            models[i] = model, band
            report['clods'] += 1
            report['triangles'] += tris
        report['near'] += len(near)
        report['far'] += len(far)
        if family.startswith('ter_') and family[4:] in reg['tiles']:
            bucket, key = 'block_objects', family[4:]
        elif family in places and not any(family.startswith(p) for p in reg['always_on_places']):
            bucket, key = 'place_objects', codes[family]
        else:
            # No full-detail town block in this exterior. Keep a near child and use the far proxy outside it.
            report['resident_place_families'] += 1
            label = f'p1_c{entries[0][0]:04x}'
            near_path, near_numbered, _ = L.resident_names(area, label + 'n')
            far_path, far_numbered, far_literal = L.resident_names(area, label + 'f')
            near_literal = f'../{label}n_/{label}n.trscn'
            close = [o for i in near for o in L.carrier_objects(models[i][0], L.fixed('w4l_cn', f'{i:03x}', '', 19),
                                                               (0.0, 0.0, 0.0))]
            files[near_path] = files[near_numbered] = L.scene_bytes(label + 'n', close)
            p = np.array([c['srt'][2] for _, c in entries])
            centre = tuple((p.min(0) + p.max(0)) / 2)
            hx, _, hz = (p.max(0) - p.min(0)) / 2
            dist = [(float(hx + d), 1500.0, float(hz + d)) for d in bands['l']]
            group = tier_group(L.stock()['group'], centre, *dist, near_literal, label)
            distant = [clod_object(*models[i], bands, area, 'town-far', i) for i in far]
            files[far_path] = files[far_numbered] = L.scene_bytes(label + 'f', [group, *distant], [near_literal])
            plan['root_links'].append(far_literal)
            continue
        for target, indexes in ((bucket, near), ('far_' + bucket, far)):
            plan[target].setdefault(key, []).extend(
                L.obj_to_json(clod_object(*models[i], bands, area, target, i)) for i in indexes)
    got = L.violet(copies.values())
    for dst, src in copies.items():
        if got.get(src) is None:
            raise ValueError(f'Missing selected SV clod texture: {src}')
        files[dst] = got[src]
    if area in ('p1_dk1b', 'p1_db2b') or area.startswith(('p1_dlc', 'p1_dk', 'p1_db')):
        from FY_render import changes
        files.update(changes(files, clod=True))
    return files, plan, report


# ------------------------------------------------------------------ bake

FMT = {'X32_Y32_Z32_FLOAT': ('<f4', 3), 'W16_X16_Y16_Z16_FLOAT': ('<f2', 4)}


def bake(model, srt, index, area):
    """World-space copy of a Violet clod model. Returns ({path: bytes}, {dst tex: src tex}, model path, tris, bounds)."""
    from W4_collider_convert import srt_matrix
    folder = posixpath.dirname(model)
    mdl = L.fb_read(L.violet([model])[model], 'trmdl')
    names = [f'{folder}/{m["PathName"]}' for m in mdl['Meshes']] + [f'{folder}/{m}' for m in mdl['Materials']]
    got = L.violet(names)
    msh = L.fb_read(got[names[0]], 'trmsh')
    bpath = f'{folder}/{msh["bufferFilePath"]}'
    buf = L.fb_read(L.violet([bpath])[bpath], 'trmbf')
    m = np.array(srt_matrix(*srt))
    rot = m[:, :3] / np.maximum(np.linalg.norm(m[:, :3], axis=0), 1e-12)
    lo, hi, tris = np.full(3, np.inf), np.full(3, -np.inf), 0
    for mesh, b in zip(msh['Meshes'], buf['TRMeshBuffers']):
        decl = mesh['vertexDeclaration'][0]
        stride = decl['vertexElementSizes'][0]['elementSize']
        raw = bytearray(bytes(b['VertexBuffer'][0]['Bytes']))
        n = len(raw) // stride
        arr = np.frombuffer(raw, np.uint8)[:n * stride].reshape(n, stride).copy()
        for e in decl['vertexElements']:
            if e['vertexUsage'] not in ('POSITION', 'NORMAL', 'TANGENT', 'BINORMAL'):
                continue
            dt, k = FMT.get(e['vertexFormat'], (None, 0))
            if dt is None:
                raise ValueError(f'{model}: {e["vertexUsage"]} {e["vertexFormat"]} not handled')
            off = e.get('vertexElementOffset', 0)
            w = np.dtype(dt).itemsize * k
            v = arr[:, off:off + w].copy().view(dt).reshape(n, k).astype(np.float64)
            if e['vertexUsage'] == 'POSITION':
                v[:, :3] = v[:, :3] @ m[:, :3].T + m[:, 3]
                lo, hi = np.minimum(lo, v[:, :3].min(0)), np.maximum(hi, v[:, :3].max(0))
            else:
                v[:, :3] = v[:, :3] @ rot.T
            arr[:, off:off + w] = v.astype(dt).view(np.uint8).reshape(n, w)
        b['VertexBuffer'][0]['Bytes'] = list(arr.tobytes())
        tris += sum(p['indexCount'] for p in mesh['meshParts']) // 3
    v3 = lambda v: {'X': float(v[0]), 'Y': float(v[1]), 'Z': float(v[2])}
    c = (lo + hi) / 2
    r = float(np.linalg.norm(hi - lo) / 2)
    for mesh in msh['Meshes']:
        mesh['boundingBox'] = {'MinBound': v3(lo), 'MaxBound': v3(hi)}
        mesh['clipSphere'] = {**v3(c), 'Radius': r}
    mdl['Bounds'] = {'MinBound': v3(lo), 'MaxBound': v3(hi)}
    mdl['Field_06'] = {**v3(c), 'W': r}
    dst_folder = f'field_graphic/p1/{area}_cl{index:03x}'
    stem = posixpath.basename(L.fixed(dst_folder + '/', f'{area}_clod_model_{index:03x}', '.trmdl', 59))[:-6]
    mdl['Meshes'] = [{'PathName': f'{stem}.trmsh'}]
    mdl['Materials'] = [f'{stem}.trmtr']
    msh['bufferFilePath'] = f'{stem}.trmbf'
    copies = {}
    rows = [r for p in names[len(mdl['Meshes']):] for r in L.fb_read(got[p], 'trmtr')['Materials']]
    for row in rows:
        for t in row['Textures']:
            src = posixpath.normpath(posixpath.join(folder, t['File']))
            dst = f'field_graphic/p1/{area}_ctx/{posixpath.basename(src)}'
            if copies.setdefault(dst, src) != src:
                raise ValueError(f'clod texture name clash {dst}')
            t['File'] = f'../{area}_ctx/{posixpath.basename(src)}'
    files = {f'{dst_folder}/{stem}.trmdl': L.fb_write(mdl, 'trmdl'), f'{dst_folder}/{stem}.trmsh': L.fb_write(msh, 'trmsh'),
             f'{dst_folder}/{stem}.trmbf': L.fb_write(buf, 'trmbf'), f'{dst_folder}/{stem}.trmtr': L.fb_write({'Materials': rows}, 'trmtr')}
    return files, copies, f'{dst_folder}/{stem}.trmdl', tris, (lo, hi)


def staged_places(area):
    path = L.STAGING / area / 'overlay' / 'overlay-manifest.json'
    if not path.exists():
        return set()
    import W4_streamed_world as W
    rows = {r['logical_path'] for r in json.loads(path.read_text())['files']}
    reg = L.region(area)
    out = set()
    for fam, code in place_codes(area).items():
        if W.names('bp', code)[0] in rows:
            out.add(fam)
    return out


def place_codes(area):
    """clod family -> place block code."""
    if area == 'p1_wrld':
        import W4_streamed_world as W
        out = {}
        for town in W.TOWNS:                        # town_t08 -> t08 ; town_c01 covers c01_01/_02/_03 families
            out[f'{town}_field'] = W.PLACE_CODE[town]
            for k in ('01', '02', '03'):
                out[f'{town}_{k}_field'] = W.PLACE_CODE[town]
        return out
    import W4D_dlc_world as D
    return {p['family']: code for code, p in D.REGIONS[area]['places'].items()}


def build(area, only_tile=None):
    import W4D2_dlc_parity as D2
    if (area == 'p1_wrld' or area in D2.TIERED) and os.environ.get('W4V_CLOD_LEVEL', 'streamed') == 'streamed':
        return streamed(area, only_tile)               # W4D2: the versioned DLC stages use CC's tiers too
    reg = L.region(area)
    sel = selected(area)
    places = staged_places(area)
    codes = place_codes(area)
    files, copies = {}, {}
    plan = {'mode': {'level': LEVEL}, 'block_objects': {}, 'place_objects': {}, 'root_links': []}
    always, report = [], {'clods': 0, 'triangles': 0, 'in_tile_blocks': 0, 'in_place_blocks': 0, 'always_on': 0,
                          'skipped_outside': 0}
    for i, c in enumerate(sel):
        fam = c['family']
        pos = c['srt'][2]
        tile = fam[4:] if fam.startswith('ter_') else L.tile_of(reg, pos[0], pos[2])
        if only_tile and tile != only_tile:
            continue
        f, cp, model, tris, _ = bake(c['model'], c['srt'], i, area)
        files.update(f)
        copies.update(cp)
        report['clods'] += 1
        report['triangles'] += tris
        on = any(fam.startswith(p) for p in reg['always_on_places'])
        if fam.startswith('ter_') and tile in reg['tiles']:
            plan['block_objects'].setdefault(tile, []).append(L.obj_to_json(L.combine_lod(model, area, 'clod', i)))
            report['in_tile_blocks'] += 1
        elif not on and fam in places:
            plan['place_objects'].setdefault(codes[fam], []).append(L.obj_to_json(L.combine_lod(model, area, 'clod', i)))
            report['in_place_blocks'] += 1
        elif tile is None and not on:
            report['skipped_outside'] += 1
        else:                                         # Mesagoza (own area) and towns not staged: always visible
            always += L.carrier_objects(model, L.fixed('w4v_c', f'{i:03x}', '', 19), (0.0, 0.0, 0.0))
            report['always_on'] += 1
    if always:
        logical, numbered, literal = L.resident_names(area, f'{area}_clr')
        files[logical] = files[numbered] = L.scene_bytes(f'{area}_clr', always)
        plan['root_links'].append(literal)
    got = L.violet(set(copies.values()))
    missing = sorted(s for s in copies.values() if got.get(s) is None)
    if missing:
        raise ValueError(f'clod textures missing: {missing[:5]}')
    for dst, src in copies.items():
        files[dst] = got[src]
    report['files'] = len(files)
    report['bytes'] = sum(map(len, files.values()))
    report['level'] = LEVEL
    if area in ('p1_dk1b', 'p1_db2b') or area.startswith(('p1_dlc', 'p1_dk', 'p1_db')):
        from FY_render import changes
        files.update(changes(files, clod=True))
    return files, plan, report


def check(area='p1_wrld'):
    tile = {'p1_wrld': '04_04', 'p1_dlc1': '11_01', 'p1_dlc2': '21_03'}[area]
    cs = census(area)
    files, plan, report = build(area, only_tile=tile)
    fams = defaultdict(lambda: defaultdict(int))
    for c in cs:
        fams[c['family']][c['level']] += 1
    return {'census_clods': len(cs), 'families': len(fams), 'selected': len(selected(area)), 'tile': tile, **report,
            'block_objects': {t: len(v) for t, v in plan['block_objects'].items()}}


# ------------------------------------------------------------------ static horizon preview

def _model_tris(path_files, model_path):
    """World triangles + per-triangle albedo colour of a baked model (from the in-memory files)."""
    from W10C_tex import decode
    folder = posixpath.dirname(model_path)
    stem = posixpath.basename(model_path)[:-6]
    msh = L.fb_read(path_files[f'{folder}/{stem}.trmsh'], 'trmsh')
    buf = L.fb_read(path_files[f'{folder}/{stem}.trmbf'], 'trmbf')['TRMeshBuffers']
    mtr = {r['Name']: r for r in L.fb_read(path_files[f'{folder}/{stem}.trmtr'], 'trmtr')['Materials']}
    out_t, out_c = [], []
    for mesh, b in zip(msh['Meshes'], buf):
        decl = mesh['vertexDeclaration'][0]
        stride = decl['vertexElementSizes'][0]['elementSize']
        raw = np.frombuffer(bytes(b['VertexBuffer'][0]['Bytes']), np.uint8)
        n = len(raw) // stride
        pos = raw[:n * stride].reshape(n, stride)[:, :12].copy().view('<f4').reshape(n, 3).astype(np.float64)
        idx = np.frombuffer(bytes(b['IndexBuffer'][0]['Bytes']), '<u2' if mesh['IndexType'] == 'SHORT' else '<u4')
        for p in mesh['meshParts']:
            o = p.get('indexOffset', 0)
            t = idx[o:o + p['indexCount']].reshape(-1, 3)
            row = mtr.get(p['MaterialName'])
            col = np.array([0.45, 0.45, 0.42])
            tex = next((x['File'] for x in (row or {}).get('Textures', []) if x['Name'] == 'BaseColorMap'), None)
            if tex:
                tp = posixpath.normpath(posixpath.join(folder, tex))
                if tp in path_files:
                    img, _ = decode(path_files[tp])
                    col = img[..., :3].reshape(-1, 3).mean(0) / 255.0
            out_t.append(pos[t])
            out_c.append(np.tile(col, (len(t), 1)))
    return np.concatenate(out_t), np.concatenate(out_c)


def preview(area, png, eye=None, yaw_deg=None, size=(1600, 600), fov=70.0):
    """Painter's-algorithm horizon render from `eye`: left = W4 LOD ground only (what the hzn runs showed),
    right = LOD ground + SV clods. Flat Lambert shading with a fixed sun; colours = LOD bake / clod albedo mean."""
    from PIL import Image, ImageDraw
    from W4_area_import import read_tile, tile_origin
    from W4_lod import heights
    from W4_ground_blend import lod_albedo
    reg = L.region(area)
    eye = np.array(eye or (3400.0, 160.0, -2400.0))
    yaw = np.radians(yaw_deg if yaw_deg is not None else 225.0)
    fwd = np.array([np.sin(yaw), 0.0, np.cos(yaw)])
    right = np.array([fwd[2], 0.0, -fwd[0]])
    up = np.array([0.0, 1.0, 0.0])
    sun = np.array([0.4, 0.8, 0.3]) / np.linalg.norm([0.4, 0.8, 0.3])
    W, H = size
    f = (W / 2) / np.tan(np.radians(fov) / 2)

    def project(tris):
        rel = tris - eye
        z = rel @ fwd
        x = rel @ right
        y = rel @ up
        ok = (z > 5).all(1)
        return np.stack([W / 2 + f * x / np.maximum(z, 1e-3), H / 2 - f * y / np.maximum(z, 1e-3)], -1), z.mean(1), ok

    ground_t, ground_c = [], []
    step = 16
    for tile in reg['tiles']:
        info, words = read_tile(tile)
        if words is None:
            continue
        h = heights(words, info['width'])[::step, ::step]
        ox, oz = (float(v) for v in tile_origin(tile, info['row_bounds_x'], info.get('bounds_z')))
        alb = lod_albedo(tile, 32)[..., :3] / 255.0
        n = h.shape[0]
        xs = ox + np.arange(n) * 500.0 / (n - 1)
        zs = oz + np.arange(n) * 500.0 / (n - 1)
        for j in range(n - 1):
            for i in range(n - 1):
                a = (xs[i], h[j, i], zs[j]); b = (xs[i], h[j + 1, i], zs[j + 1])
                c = (xs[i + 1], h[j + 1, i + 1], zs[j + 1]); d = (xs[i + 1], h[j, i + 1], zs[j])
                col = alb[min(j, 31), min(i, 31)]
                ground_t += [(a, b, c), (a, c, d)]
                ground_c += [col, col]
    ground_t, ground_c = np.array(ground_t), np.array(ground_c)
    files, plan, _ = build(area)
    models = [L.obj_from_json(o) for v in plan['block_objects'].values() for o in v]
    from W4V_probe import strings
    clod_t, clod_c = [], []
    for o in models:
        mp = next(s for s in strings(o['payload']) if s.endswith('.trmdl'))
        t, c = _model_tris(files, mp)
        clod_t.append(t)
        clod_c.append(c)
    for name, sel in (('always', None),):
        pass
    clod_t = np.concatenate(clod_t) if clod_t else np.zeros((0, 3, 3))
    clod_c = np.concatenate(clod_c) if clod_c else np.zeros((0, 3))
    sky = (205, 225, 240)

    def render(tris, cols):
        img = Image.new('RGB', (W, H), sky)
        d = ImageDraw.Draw(img)
        p2, depth, ok = project(tris)
        nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        nrm *= np.sign(nrm[:, 1:2] + 1e-9)
        shade = 0.45 + 0.55 * np.clip(nrm @ sun, 0, 1)
        fogt = np.clip(depth / 6000.0, 0, 1)[:, None] * 0.6
        rgb = (cols * shade[:, None]) * (1 - fogt) + np.array(sky) / 255.0 * fogt
        for k in np.argsort(-depth):
            if ok[k]:
                d.polygon([tuple(v) for v in p2[k]], fill=tuple(int(255 * min(1, x)) for x in rgb[k]))
        return img

    left = render(ground_t, ground_c)
    right_img = render(np.concatenate([ground_t, clod_t]), np.concatenate([ground_c, clod_c]))
    out = Image.new('RGB', (W, 2 * H + 8), (0, 0, 0))
    out.paste(left, (0, 0))
    out.paste(right_img, (0, H + 8))
    out.save(png)
    return {'eye': eye.tolist(), 'yaw': float(np.degrees(yaw)), 'ground_tris': len(ground_t), 'clod_tris': len(clod_t)}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--census']:
        cs = census(a[1] if len(a) > 1 else 'p1_wrld')
        print(json.dumps([{k: v for k, v in c.items() if k != 'stands_for'} | {'stands_for': len(c['stands_for'])} for c in cs], indent=1, default=str))
    elif a[:1] == ['--check']:
        print(json.dumps(check(a[1] if len(a) > 1 else 'p1_wrld'), indent=1, default=str))
    elif a[:1] == ['--build']:
        files, plan, report = build(a[1])
        report['layer'] = L.write_layer(a[1], 'clod', files, plan)
        print(json.dumps(report, default=str))
    elif a[:1] == ['--preview']:
        eye = tuple(map(float, a[3:6])) if len(a) >= 6 else None
        yaw = float(a[6]) if len(a) >= 7 else None
        print(json.dumps(preview(a[1], a[2], eye, yaw)))
    else:
        raise SystemExit(__doc__)
