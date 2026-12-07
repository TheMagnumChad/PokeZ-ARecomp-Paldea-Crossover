"""XT round 37: the native Area Zero wild layer (VT request xt-request-az-native.md), from VT8's Compass projection
(private/uv-az-spawns-02-compass: 28,077 points, all versions, location-joined) with the W18 custom paradoxes
(XT_custom_spawns.az at a chosen PARADOX factor), written by W5D's DLC writer for one more region, 'areazero':
  area p1_az0b (W4Z), carrier az01, zone p1_az0b_wild_az01, objects spn_az_<ordinal>, encounters ect_az_*;
  500-unit tiles over the crater (x 1750.., z -1990..), one leaf per (tile, biome), per-tile streaming blocks.
p1_az0b XYZ = SV XYZ (W4Z), so point positions are used as they are.
Rules:
  - FSYS_SCENARIO_GAME_CLEAR rows keep flag_condition FSYS_SCENARIO_GAME_CLEAR (registered by W7/AJ; GC sets it).
  - Compass_PERRINPARADOX is not in the port's system flag table (ET/MH15/OV): those rows are DROPPED (absent = off;
    an unregistered flag_condition name is not relied on). PERRIN_MODE = 'gate' keeps them gated once W7 registers it.
  - Ditto hold (HOLD_SPECIES, default 132): no Ditto row may remain (Area Zero has none today).
  - Gates: every Area Zero paradox species (SV dev 978-993 via the W12 remap; Perrin's six only in 'gate' mode) and
    881-883 have spawner entries; no held species.
Output (XT layer format: romfs/ + <name>.json): private/xt-wild-az-01-f10 / -f05 (factor 1.0 / 0.5) and the
arrival cut xt-wild-az-01a (<=18 single points at the Zero Gate landing, factor 1.0) for a first proof run.
The p1_az0b root needs one SubScene link (manifest 'w4_root_link'): applied at mount time, as W5D_native does for
the DLC roots (root_patch below gives the patched root bytes).
  build [FACTOR...]     default factors 1.0 0.5 (+ arrival cut)
  gates LAYER           re-run the paradox/hold gates on a built layer
  root SRC_ROOT DST     patched p1_az0b root (W5D.root_patch) for the mount
"""
import json, os, sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = Path(os.environ.get('XT_AZ_SRC') or PRIV / 'uv-az-spawns-02-compass')   # VT8 stage for this copy
REGION = 'areazero'
X0, Z0 = 1750.0, 1990.0                     # crater colliders span x 1783..2963, z -1997..-3075 (W4Z)
PERRIN_FLAG, PERRIN_MODE = 'Compass_PERRINPARADOX', 'drop'
HOLD = {int(s) for s in os.environ.get('HOLD_SPECIES', '132').split(',') if s}


def setup():
    import W5D_build_spawns as W
    if REGION not in W.REGIONS:
        W.REGIONS[REGION] = {'area': 'p1_az0b', 'code': 'az', 'carrier': 'az01', 'field': None, 'prefix': 'z',
                             'arrival': (2207.94, 9.212, -2890.41),
                             'arrival_name': 'Zero Gate descent landing (W4Z start, SV map_change_field_to_atlantis)'}
        W.DLC_WATER_SUBSTANCES[REGION] = frozenset()
        tile_of, tile_centre = W.tile_of, W.tile_centre

        def az_tile(region, x, z):
            if region != REGION:
                return tile_of(region, x, z)
            return f'z{min(3, max(0, int((x - X0) // 500)))}_{min(3, max(0, int((-z - Z0) // 500))):02}'

        def az_centre(tile):
            if tile[0] != 'z':
                return tile_centre(tile)
            return (X0 + int(tile[1]) * 500 + 250.0, -(Z0 + int(tile[3:5]) * 500) - 250.0)
        W.tile_of, W.tile_centre = az_tile, az_centre
    return W


def points(factor):
    import XT_custom_spawns as C
    proj = json.loads((SRC / 'projection.json').read_text())
    pools, notes = C.az_pools(proj['pools'], factor)
    keep, dropped = [], Counter()
    for pool in pools:
        rows = []
        for r in pool:
            if r[8] == PERRIN_FLAG and PERRIN_MODE == 'drop':
                dropped[r[1]] += 1
                continue
            assert float(r[6]).is_integer(), ('weight must be an integer', r)
            rows.append(tuple(r[:6]) + (int(r[6]),) + tuple(r[7:]))
        keep.append(tuple(rows))
    pts = [(p[0], (p[1], p[2], p[3]), tuple(p[4]), keep[p[5]]) for p in proj['points'] if keep[p[5]]]
    return proj, pts, notes, dropped


def write(name, additions, partitions, meta, W):
    from AO_build_spawns import encode_tables
    from AO_merge_tables import LOGICAL
    from W9_boss_build import za_table
    out = PRIV / name
    assert not out.exists(), out
    stock = {key: za_table(key) for key in LOGICAL}
    scenes = W.ZoneScenes(REGION)
    tables = encode_tables(stock, additions) | scenes.zone_tables()
    files = {logical: body for logical, (body, *_) in tables.items()}
    files |= scenes.files(partitions, smoke=meta['scope'] == 'arrival')
    rows = {}
    for rel, body in sorted(files.items()):
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
        rows[rel] = {'sha256': sha256(body).hexdigest(), 'bytes': len(body)}
    n = W.names(REGION)
    (out / f'{name}.json').write_text(json.dumps({'name': name, 'src': 'XT_az_native.py', **meta,
        'area_scene_name': n['area'], 'zone_id': n['carrier'], 'zone_name': n['zone'],
        'w4_root_link': {'root_scene': n['root_scene'], 'link': n['link'], 'applied': 'at mount time'},
        'counts': {k: len(v) for k, v in additions.items()}, 'files': rows}, indent=0))
    print(name, json.dumps({k: len(v) for k, v in additions.items()}), len(rows), 'files', flush=True)


def gates(name):
    import XT_fixed_check as F
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    t = F.tables(name)
    enc = {e['id']: e for e in t['encount']}
    seen = Counter(enc[e['encountDataId']]['devNo'] for s in t['spawner'] for e in s.get('encountDataInfoList') or []
                   if e['encountDataId'] in enc and enc[e['encountDataId']]['id'].startswith('ect_az_'))
    perrin = (980, 987, 1017, 1018, 1019, 1020)     # Compass gates these six only by Compass_PERRINPARADOX
    need = [int(remap.get(str(d), d)) for d in range(978, 994) if d not in perrin] + [881, 882, 883]
    if PERRIN_MODE == 'gate':
        need += [int(remap.get(str(d), d)) for d in perrin]
    held = {int(remap.get(str(s), s)) for s in HOLD}
    missing = [d for d in need if not seen[d]]
    bad = missing + [f'held:{d}' for d in held if seen[d]]
    print(json.dumps({'layer': name, 'paradox_entries': {d: seen[d] for d in need}, 'fail': bad}))
    return not bad


def build(*factors):
    W = setup()
    factors = [float(f) for f in factors] or [1.0, 0.5]
    ok = True
    for i, factor in enumerate(factors):
        proj, pts, notes, dropped = points(factor)
        n = W.names(REGION)
        meta_base = {'factor': factor, 'perrin_mode': PERRIN_MODE, 'perrin_rows_dropped': dict(dropped),
                     'source': str(SRC), 'source_sha256': sha256((SRC / 'projection.json').read_bytes()).hexdigest(),
                     'native_registration_verified': False}
        cuts = [('world', pts)]
        if i == 0:
            arrival, _ = W.arrival_points(REGION, pts)
            cuts.append(('arrival', arrival))
        for scope, sel in cuts:
            name = f'xt-wild-az-01-f{round(factor * 10):02d}' if scope == 'world' else 'xt-wild-az-01a'
            additions = W.project(n['code'], n['zone'], n['carrier'], sel, single=scope == 'arrival')
            parts = defaultdict(list)
            for ordinal, xyz, (_, biome, _), _ in sel:
                parts[W.tile_of(REGION, xyz[0], xyz[2]), biome].append((W.object_name(n['code'], ordinal), xyz))
            write(name, additions, parts, {**meta_base, 'scope': scope, 'points': len(sel), 'partitions': len(parts)}, W)
            if scope == 'world':
                ok &= gates(name)
    sys.exit(0 if ok else 1)


def root(src, dst):
    W = setup()
    Path(dst).write_bytes(W.root_patch(Path(src).read_bytes(), REGION))
    print(dst)


if __name__ == '__main__':
    a = sys.argv[1:]
    {'build': lambda: build(*a[1:]), 'root': lambda: root(a[1], a[2]), 'gates': lambda: sys.exit(0 if gates(a[1]) else 1)}[a[0]]()
