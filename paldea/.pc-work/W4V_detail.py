"""W4V (Claude child, W4 visuals): the tile's own Violet streaming content + world-space LOD tiles.

1. detail (Paldea p1_wrld): W4's tile part imports only the terrain root's tree instancers (ter_XX_YY.trtrr:
   6 roots on 05_01). Each tile's own Violet streaming scenes were never imported:
     ter_XX_YY_streaming_s  grass sets (plants_un_main_grass_set01_01..03), flowers (amapola), bushes, rocks,
                            cliff grass   -> the "no SV grass/plant clutter" of w4-ws-ground-a01
     ter_XX_YY_streaming_m  SV's real cliff meshes (ground_un_region00_cliff*), fences, doors -> without them
                            the cliffs are the bare heightfield step (faceted, hard edge, f10700)
     ter_XX_YY_streaming_l  landmarks (05_01: the lighthouse)
   This layer builds them as a second streamed part per tile (p1_v<area><key>, W4_area_scene.build with the
   scenes as donors, the same path the DLC worlds use for their cells' s/m scenes), linked in the tile's block
   group, so they stream with the tile. Collision: W4V_DETAIL_COL (za default = converted Z-A blocks; none =
   visual only). Animation clips staged (W4_ANIM_COMPANIONS=1, the town-stall fix).
   The DLC areas already import their cells' s/m scenes in the tile parts (W4D), so this layer is Paldea only.
2. lod: Z-A's CombineLODEntity draws world-space models (stock Lumiose clods: entity position 0, model bounds at
   the block). W4_lod writes anchor-local LOD meshes (relative to the tile corner), so in 'combine' mode all
   100 LOD tiles draw stacked at the map origin and the horizon has no terrain (ws-ground-a01 f10700: flat cut
   to sky). This layer rebuilds the same LOD files with world-space vertices (same paths; the carrier anchor
   becomes 0, so 'under' scenes would need the same) and replaces them in the overlay.

usage: W4V_detail.py --plan            light: per tile donor scenes and their instance/model counts
       W4V_detail.py --build p1_wrld   HEAVY (slot job): one watched child per tile, resumable
       W4V_detail.py --build p1_wrld --lod   world-space LOD tiles (light-heavy: ~100 x 5 s)
"""
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import W4V_layers as L

COL = os.environ.get('W4V_DETAIL_COL', 'za')
SRT_VERSION = os.environ.get('W4_SRT_VERSION', '2')       # collider SRT convention (W4_collider_convert)
BANDS = ('s', 'm', 'l')


def donor_scenes(area, tile):
    reg = L.region(area)
    paths = [f'{reg["unity"]}/ter_{tile}_streaming_{b}_/ter_{tile}_streaming_{b}_0.trscn' for b in BANDS]
    got = L.violet(paths)
    return [p for p in paths if got.get(p) and _objects(got[p])]


def _objects(body):
    """Object count of a Violet scene. Empty streaming scenes exist (04_03: three 80-byte scenes) and made the
    composer fail with composed_scene_source_batch_limit (no donors)."""
    import W4_scene_write as sw
    try:
        return len(sw.parse(body)['objects'])
    except Exception:
        return 1                                         # unknown form: let the composer decide


def plan(area='p1_wrld'):
    from W4V_probe import strings
    reg = L.region(area)
    out = {}
    for tile in reg['tiles']:
        ps = donor_scenes(area, tile)
        got = L.violet(ps)
        out[tile] = {p.rsplit('/', 1)[-1][:-8]: {'trins': sum(s.endswith('.trins') for s in strings(got[p])),
                                                 'models': len({s for s in strings(got[p]) if s.endswith('.trmdl')})}
                     for p in ps}
    return out


def part_stem(area, tile, band=''):
    return f'p1_v{area[3:5]}{L.key(tile)}{band}'


def _anim_exts():
    import W4_area_import
    return W4_area_import.PATH_EXTENSIONS


def tile_child(area, tile, band=''):
    """Child process: build one tile's detail part into the layer folder. band ('s'/'m'/'l') builds only that
    streaming scene as its own part p1_v<area><key><band> (fallback when the three together exceed the composer's
    source batch limit: 04_03 in w4v-wrld-st01)."""
    from violet_scene_bedroom_additive_collision import metadata
    os.environ['W4_PLACE_COL'] = COL if COL != 'none' else 'none'
    os.environ['W4_ANIM_COMPANIONS'] = '1'
    import W4_area_scene as scene_mod
    scenes = donor_scenes(area, tile)
    if band:
        scenes = [s for s in scenes if f'_streaming_{band}_/' in s]
    out = L.layer_dir(area, 'detail')
    pdir = out / 'parts' / (f'{tile}_{band}' if band else tile)
    if not scenes:
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / 'rows.json').write_text(json.dumps({'stats': {'tile': tile, 'scenes': []}, 'rows': []}))
        print(json.dumps({'tile': tile, 'scenes': 0}))
        return
    built = scene_mod.build([tile], area=f'p1v{L.key(tile)}', part=True, sky=False, terrain=False, scenes=tuple(scenes))
    logical, numbered, literal = L.part_names(area, part_stem(area, tile, band))
    files = {logical: built['scene'], numbered: built['scene']}
    for cp, body, _ in built['colliders']:
        files[cp] = body
    files.update(built['render_files'])
    rows = []
    for path, body in files.items():
        row = metadata(path, body)
        target = out / 'files' / row['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        # NV 2026-12-02: copy-on-write; composed overlays and QA mounts hard-link layer files, never write through them
        _pending = target.with_name(target.name + '.tmp')
        _pending.write_bytes(body)
        _pending.replace(target)
        rows.append(row)
    stats = {'tile': tile, 'scenes': [s.rsplit('/', 1)[-1] for s in scenes], 'colliders': len(built['colliders']),
             'render_files': len(built['render_files']), 'place_roots': built['place_roots'], 'literal': literal,
             'place_collision': built['place_collision'], 'col': COL, 'srt_version': SRT_VERSION,
             # UE 2026-12-02: W4_area_import freezes its suffix set at import (W4V_layers imports it at the top of
             # this file), so the env set above came too late for every earlier part; stamp what really applied.
             'anim': '1' if '.tracs' in _anim_exts() else '0'}
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / 'rows.json').write_text(json.dumps({'stats': stats, 'rows': rows}))
    print(json.dumps({k: v for k, v in stats.items() if k != 'place_collision'}))


def band_split(area, tile, env, summary):
    """Build each streaming band of a tile as its own part and merge them into parts/<tile>/rows.json."""
    from W4_regions import run_watched
    out = L.layer_dir(area, 'detail')
    rows, stats = [], {'tile': tile, 'scenes': [], 'colliders': 0, 'render_files': 0, 'place_roots': 0,
                       'literals': [], 'col': COL, 'bands': {}}
    for band in BANDS:
        if not any(f'_streaming_{band}_/' in s for s in donor_scenes(area, tile)):
            continue
        done = out / 'parts' / f'{tile}_{band}' / 'rows.json'
        if not done.exists():
            try:
                run_watched(['W4V_detail.py', '--tile', area, tile, band], env)
            except SystemExit as error:
                stats['bands'][band] = 'failed: ' + str(error)[-300:]
                summary['failed'][f'{tile}_{band}'] = str(error)[-600:]
                print(tile, band, 'FAILED', flush=True)
                continue
        part = json.loads(done.read_text())
        st = part['stats']
        rows += part['rows']
        stats['bands'][band] = 'ok'
        stats['anim'] = '1' if st.get('anim') == '1' and stats.get('anim', '1') == '1' else '0'    # UE stamp
        stats['scenes'] += st.get('scenes', [])
        for k in ('colliders', 'render_files'):
            stats[k] += st.get(k, 0)
        stats['place_roots'] += st.get('place_roots', 0) if isinstance(st.get('place_roots'), int) else 0
        if st.get('literal'):
            stats['literals'].append(st['literal'])
    if not stats['literals']:
        summary['failed'][tile] = 'every band failed'
        return False
    pdir = out / 'parts' / tile
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / 'rows.json').write_text(json.dumps({'stats': stats, 'rows': rows}))
    print(tile, 'band split', stats['bands'], flush=True)
    return True


def build_detail(area):
    from W4_regions import run_watched
    if area != 'p1_wrld':
        raise SystemExit('detail: the DLC tile parts already carry their s/m scenes (W4D); Paldea only')
    reg = L.region(area)
    out = L.layer_dir(area, 'detail')
    summary = {'parts': {}, 'failed': {}}
    env = dict(os.environ)
    env['W4_ANIM_COMPANIONS'] = '1'            # UE: must be in the child's env before it imports W4_area_import
    anim_restage = os.environ.get('W4V_DETAIL_ANIM_RESTAGE') == '1'    # UE: rebuild parts staged without companions
    for tile in reg['tiles']:
        done = out / 'parts' / tile / 'rows.json'
        if done.exists():
            st = json.loads(done.read_text())['stats']
            # W4_SRT_VERSION (W4_collider_convert): parts converted before the SRT fix carry no stamp = version 1
            if (st.get('col', COL) != COL or (COL != 'none' and st.get('scenes') and st.get('srt_version', '1') != SRT_VERSION)
                    or (anim_restage and st.get('scenes') and st.get('anim') != '1')):
                done.unlink()
        if not done.exists():
            t0 = time.monotonic()
            try:
                text, peak = run_watched(['W4V_detail.py', '--tile', area, tile], env)
            except SystemExit as error:
                if 'composed_scene_source_batch_limit' not in str(error) and 'composed_scene_node_limit' not in str(error):
                    summary['failed'][tile] = str(error)[-600:]
                    print(tile, 'FAILED', flush=True)
                    continue
                merged = band_split(area, tile, env, summary)       # one part per streaming band
                if not merged:
                    continue
                peak = 'band split'
            print(tile, round(time.monotonic() - t0), 's', peak, 'GB', flush=True)
        summary['parts'][tile] = json.loads(done.read_text())['stats']
    rows, plan_ = [], {'mode': {'col': COL}, 'block_links': {}, 'colliders': {}}
    for tile, st in summary['parts'].items():
        rows += json.loads((out / 'parts' / tile / 'rows.json').read_text())['rows']
        if st.get('scenes'):
            plan_['block_links'][tile] = st.get('literals') or [st['literal']]
            plan_['colliders'][tile] = st.get('colliders', 0)
    seen = {}
    for r in rows:
        if seen.setdefault(r['logical_path'], r['sha256']) != r['sha256']:
            raise SystemExit(f'two detail parts wrote different bytes to {r["logical_path"]}')
    rows = list({r['logical_path']: r for r in rows}.values())
    from W4_area_import import za_overlap
    overlap = za_overlap([r['logical_path'] for r in rows])
    if overlap:
        raise SystemExit(f'detail paths overlap the Z-A catalogue: {overlap[:5]}')
    (out / 'layer.json').write_text(json.dumps({'layer': 'detail', 'area': area, 'rows': rows, 'plan': plan_}))
    return {'tiles': len(summary['parts']), 'failed': summary['failed'], 'files': len(rows),
            'colliders': sum(plan_['colliders'].values()), 'max_tile_colliders': max(plan_['colliders'].values(), default=0)}


# ------------------------------------------------------------------ world-space LOD

def build_lod(area):
    if area == 'p1_wrld':
        from W4L_seams import stage
        return stage()
    import W4D2_dlc_parity as D2
    if area in D2.TIERED:                              # W4D2: CC's world-space tiers + seams for the W4D versioned DLC
        return D2.stage_lod(area)
    import W4_lod
    from probe_world_resources import _Budget
    from time import monotonic
    from za_poco_visible_surface import VERTEX
    manifest = json.loads((L.STAGING / area / 'overlay' / 'overlay-manifest.json').read_text())
    if manifest.get('lod_mode') != 'combine':
        raise SystemExit('lod layer: only for LOD mode combine (the under scene places anchor-local carriers)')
    original = W4_lod.tile_mesh

    def world_mesh(words, size, origin):
        anchor, local, idx, stream, stats = original(words, size, origin)
        out = bytearray(stream)
        for at in range(0, len(out), VERTEX.size):
            v = list(VERTEX.unpack_from(out, at))
            v[0] += anchor[0]; v[1] += anchor[1]; v[2] += anchor[2]
            VERTEX.pack_into(out, at, *v)
        world = tuple((p[0] + anchor[0], p[1] + anchor[1], p[2] + anchor[2]) for p in local)
        stats['space'] = 'world'
        return (0.0, 0.0, 0.0), world, idx, bytes(out), stats
    W4_lod.tile_mesh = world_mesh
    files, replaces, stats = {}, [], {}
    staged = {r['logical_path'] for r in manifest['files']}
    reg = L.region(area)
    for tile in reg['tiles']:
        b = _Budget()
        b.deadline = monotonic() + 600
        _, lod_files, st = W4_lod.build(tile, b)
        for p, body in lod_files.items():
            if p.endswith(('.trmsh', '.trmbf', '.trmdl')):     # geometry only; textures/materials unchanged
                files[p] = body
                if p in staged:
                    replaces.append(p)
        stats[tile] = {k: st[k] for k in ('vertices', 'triangles')}
    W4_lod.tile_mesh = original
    rep = L.write_layer(area, 'lod', files, {'replaces': replaces})
    return {'tiles': len(stats), 'replaces': len(replaces), **rep}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--plan']:
        print(json.dumps(plan(a[1] if len(a) > 1 else 'p1_wrld'), indent=1))
    elif a[:1] == ['--tile']:
        tile_child(a[1], a[2], a[3] if len(a) > 3 else '')
    elif a[:1] == ['--build'] and '--lod' in a:
        print(json.dumps(build_lod(a[1])))
    elif a[:1] == ['--build']:
        print(json.dumps(build_detail(a[1])))
    else:
        raise SystemExit(__doc__)
