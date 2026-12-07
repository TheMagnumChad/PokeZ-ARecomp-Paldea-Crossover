"""XT round 13: three town-spawn variants of xt-wild-paldea-03 for the user to pick (static; proposal layers).

Common rule (all variants): inside BB town footprints (t01..t09, c01..c03) only species that are non-aggressive in
Violet's behaviour (W16 sv_features.player_reaction not BT_BATTLE_* / EXCL_CHASE / EXCL_HEADLONG) and smaller than
MAX_HEIGHT_CM (default 100 = 1.0 m; height from the mounted W12 mod's personal rows, cm, decoded with W12's
za_personal.fbs), drawn from SV/Compass entries by their weights. Points: walkable dry ground (XU_ground.snap,
y > 26.6) and > 20 m from the town's Pokemon Center marker. Outside the footprints nothing changes vs -02.
  A  SV's own town points at ~1/4 of the surrounding density (round 12's rule) + the height filter.
  B  a fixed small number per town by footprint size (3..8 alive, sqrt-area scaled), count 1 per point; land points
     carry land species only, water/shore points (Violet point medium) carry water/air species only.
  C  B + new cloned spawners for Los Platos and Mesagoza (no SV point there): 10 m grid candidates in the footprint's
     outer ring (>= 55 % of the centroid-to-edge distance: outskirts / plaza edges), snapped on walkable ground at the
     town NPCs' median height, > 20 m from the Center, > 6 m from every town NPC holder (doorway / stall proxy; no door
     or stairs data is used), entries = calm small land entries of the surrounding SV points (300 m ring).
     Cloning = BD_spawn_scenes' method: the stock W5R sphere spawner object (donor spn_a0102_w01_v01_002) renamed to
     an equal-width spn_bt_<14 digits> with only its position patched, in a new leaf scene
     p1_wrlv_wild_bd01_pokemon_spawner_x<town> linked from that tile's streaming group scene (..._t<XXZZ>), plus a
     transform row and a spawner row (zone bd01, createScenePath p1_wrlv_wild_bd01_pokemon_object).
Outputs: private/xt-wild-paldea-03{a,b,c} and D:/Games/Paldea/temp/xt/town-variants.tsv.
Usage: XT_town_variants.py [A|B|C ...] [--height CM]
"""
import json, math, os, re, statistics, struct, sys, tempfile
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from struct import pack

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as scenes  # noqa: E402
import W5R_build as w5r  # noqa: E402
import XT_wild_town as XWT  # noqa: E402
import XT_wild_towns as XTS  # noqa: E402
from W9_flat_write import encode  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = PRIV / 'xt-wild-paldea-02'
T = Path('D:/Games/Paldea/temp/xt')
ZONE = 'p1_wrlv_wild_bd01'
BASE = f'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_zone/{ZONE}'
DONOR = 'spn_a0102_w01_v01_002'
NEW_TOWNS = ('subarea_t02', 'subarea_c01')
f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]  # noqa: E731


def heights():
    import W12_schemas as S
    body = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/avalon/data/personal_array.bin').read_bytes()
    with tempfile.TemporaryDirectory() as t:
        d, _, _ = S.flatc((S.OUT / 'za_personal.fbs').read_text(encoding='utf-8'), body, t)
    return {(e['species']['species_index'], e['species']['species_form']): e['species']['height'] for e in d['entries']}


def main(variants, max_cm):
    import AO_build_spawns as AO
    import XU_ground
    import W4Town_towns as WT
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    donor_src = selected(expected='violet', fixture=True)
    with source_game(donor_src, compass_layer(donor_src, donor_src.edition, 'compass')) as g:
        points, roster = AO.regions(g, ('paldea',))[0]['paldea']
    H = heights()
    fp = XTS.footprints()
    beh = json.loads((PRIV / 'w16/behavior/W16-behavior-table-01.json').read_text())['table']
    inv = {v: int(k) for k, v in json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map'].items()}
    keys = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    pcs = [(r['marker_xyz'][0], r['marker_xyz'][2]) for r in
           json.loads((PRIV / 'chatgpt/SP/fly-03/host/fly_rows.json').read_text())['rows']
           if r['kind'] == 'POKECEN' and r['area'] == 'p1_wrlv']
    meta = json.loads((SRC / 'xt-wild-paldea-02.json').read_text())
    files = meta['files']
    def load():
        out = {}
        for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
                     ('encount', 'encount_data_array.bin')):
            p, = [x for x in files if x.endswith('/' + n)]
            sch, _, _ = w5r.table(k)
            out[k] = (p, sch, sch.decode((SRC / 'romfs' / p).read_bytes(), enum_names=False))
        return out
    def town_of(x, z):
        return next((k for k, (_, tris) in fp.items() if XWT.inside(tris, x, z)), None)
    def ok_entry(eid, enc, medium):
        m = re.fullmatch(r'ect_bd_(\d+)_\d+_\d+', eid)
        if not m or eid not in enc:
            return False
        row = roster[int(m[1])]
        d, f = enc[eid]
        nat = inv.get(d, d)
        b = beh.get(f'{nat}-{f}') or beh.get(f'{nat}-0') or {}
        if XTS.AGGRESSIVE.match(str((b.get('sv_features') or {}).get('player_reaction') or 'BT_')):
            return False
        if (H.get((d, f)) or H.get((d, 0)) or 999) >= max_cm:
            return False
        if medium == 'land':
            return bool(row['enabletable']['land'])
        if medium == 'water':
            return any(row['enabletable'][k] for k in ('up_water', 'underwater', 'air1', 'air2'))
        return True
    def name(enc, eid):
        d, f = enc[eid]
        return keys.get(str(inv.get(d, d)), {}).get('name', str(d))
    def walk_ok(x, z, y0):
        y, status = XU_ground.snap(x, z, y0)
        return (status == 'collider' and y > 26.6 and all(math.dist((x, z), c) > 20 for c in pcs)), y
    def area(tris):
        return XTS.area_m2(tris)
    sizes = {t: math.sqrt(area(tris)) for t, (_, tris) in fp.items()}
    lo, hi = min(sizes.values()), max(sizes.values())
    target_b = {t: round(3 + 5 * (s - lo) / ((hi - lo) or 1)) for t, s in sizes.items()}
    lines = ['variant\ttown\tname\tpoints\texpected_alive_cap40\tspecies']
    for v in variants:
        tabs = load()
        enc = {r['id']: (r['devNo'], r['formNo']) for r in w5r.rows_of(tabs['encount'][2])}
        tr = {r['Name']: r for r in w5r.rows_of(tabs['transform'][2]) if r['Name'].startswith('spn_b')}
        spn_groups = [x['root'] for x in tabs['spawner'][2]['values']]
        by_obj = {o['objectName']: s for g in spn_groups for s in g for o in s['appearanceSpawnerObjectInfoList'] or []}
        town_pts = defaultdict(list)
        for n, r in tr.items():
            t = town_of(r['Position']['X'], r['Position']['Z'])
            if t:
                town_pts[t].append(n)
        keep, per_town = {}, defaultdict(lambda: defaultdict(float))
        for t, names in town_pts.items():
            cands = []
            for n in names:
                p = tr[n]['Position']
                y0 = p['Y'] + 1000.0 if p['Y'] < -500 else p['Y']
                ok, _ = walk_ok(p['X'], p['Z'], y0)
                m = re.fullmatch(r'spn_bd_(\d{14})', n)
                med = 'land'
                if m and int(m[1]) < len(points):
                    xyz, _, (_, biome, sub) = points[int(m[1])]
                    med = 'water' if 'up_water' in AO.point_medium(biome, sub) else 'land'
                ents = [e for e in by_obj[n]['encountDataInfoList'] or [] if ok_entry(e['encountDataId'], enc, med)] if n in by_obj else []
                if ok and ents:
                    cands.append((n, y0, med, ents))
            if v == 'A':
                ring = math.pi * 300 ** 2 - area(fp[t][1])
                around = sum(1 for r in tr.values() if not town_of(r['Position']['X'], r['Position']['Z'])
                             and math.dist((r['Position']['X'], r['Position']['Z']), XTS_centre(fp[t][1])) <= 300)
                target = max(1, round(area(fp[t][1]) * around / max(ring, 1) / 4)) if around else 0
            else:
                target = target_b[t]
            step = max(1.0, len(cands) / target) if target else 1
            chosen = [cands[int(i * step)] for i in range(min(target, len(cands)))]
            for n, y0, med, ents in chosen:
                keep[n] = (y0, ents)
        # rewrite: town objects not kept -> sunk; kept -> own spawner row with calm entries, count 1 (B/C) or as is (A)
        for g in spn_groups:
            out = []
            for s in g:
                objs = s['appearanceSpawnerObjectInfoList'] or []
                tin = [o for o in objs if town_of(tr[o['objectName']]['Position']['X'], tr[o['objectName']]['Position']['Z'])] \
                    if all(o['objectName'] in tr for o in objs) else []
                rest = [o for o in objs if o not in tin]
                if not tin:
                    out.append(s)
                    continue
                if rest:
                    base = deepcopy(s)
                    base['appearanceSpawnerObjectInfoList'] = rest
                    base['id'] = f"id_{rest[0]['objectName']}"
                    out.append(base)
                for o in tin:
                    n = o['objectName']
                    ns = deepcopy(s)
                    oo = deepcopy(o)
                    if v != 'A':
                        oo['appearanceInfo'] = {'minCount': 1, 'maxCount': 1}
                    ns['appearanceSpawnerObjectInfoList'] = [oo]
                    ns['id'] = f'id_{n}'
                    p = tr[n]['Position']
                    if n in keep:
                        y0, ents = keep[n]
                        p['Y'] = f32(y0)
                        ns['encountDataInfoList'] = [dict(e, maxCount=(oo.get('appearanceInfo') or {}).get('maxCount') or 1) for e in ents]
                        tot = sum(e['weight'] for e in ents) or 1
                        t = town_of(p['X'], p['Z'])
                        for e in ents:
                            per_town[t][name(enc, e['encountDataId'])] += ((oo.get('appearanceInfo') or {}).get('maxCount') or 1) * e['weight'] / tot
                    elif p['Y'] > -500:
                        p['Y'] = f32(p['Y'] - 1000.0)
                    out.append(ns)
            g[:] = out
        extra_files = {}
        if v == 'C':
            extra_files = clone_towns(fp, tr, tabs, spn_groups, enc, points, ok_entry, name, walk_ok, target_b,
                                      per_town, town_of, WT)
        write_layer(v, tabs, extra_files, meta, files)
        for t in sorted(fp, key=lambda k: (k not in ('subarea_t01', 'subarea_t02', 'subarea_c01'), k)):
            mix = per_town.get(t, {})
            total = sum(mix.values())
            s = min(1.0, 40 / total) if total else 0
            npts = sum(1 for n in keep if town_of(tr[n]['Position']['X'], tr[n]['Position']['Z']) == t) + \
                sum(1 for n in tr if n.startswith('spn_bt_') and town_of(tr[n]['Position']['X'], tr[n]['Position']['Z']) == t)
            lines.append(f"{v}\t{t}\t{fp[t][0]}\t{npts}\t{total * s:.1f}\t" +
                         ', '.join(f'{k} {x * s:.1f}' for k, x in sorted(mix.items(), key=lambda kv: -kv[1])[:6]))
    (T / 'town-variants.tsv').write_text('\n'.join(lines) + '\n')
    print('\n'.join(l for l in lines if '\tsubarea_t01\t' in l or '\tsubarea_t02\t' in l or '\tsubarea_c01\t' in l or 'subarea_t09' in l))


def XTS_centre(tris):
    return (sum(v[0] for t in tris for v in t) / (3 * len(tris)), sum(v[2] for t in tris for v in t) / (3 * len(tris)))


def clone_towns(fp, tr, tabs, spn_groups, enc, points, ok_entry, name, walk_ok, target_b, per_town, town_of, WT):
    """Variant C: new spawner objects for Los Platos and Mesagoza (BD_spawn_scenes' clone method)."""
    stock = w5r.read_stock_scenes()
    leaf = scenes.parse(stock['pokemon_spawner'])
    needle = pack('<I', len(DONOR)) + DONOR.encode()
    donor, = [o for o in leaf['objects'] if needle in o['payload']]
    dt = next(r for r in w5r.rows_of(w5r.table('transform')[1]) if r['Name'] == DONOR)
    dxyz = pack('<3f', *(dt['Position'][a] for a in 'XYZ'))
    assert donor['payload'].count(dxyz) == 1 and donor['payload'].count(DONOR.encode()) == 1
    def clone(obj, nm, branch=()):
        return dict(obj, id=scenes.object_id(nm, *branch) if obj['id'] is not None else None,
                    children=[clone(c, nm, (*branch, str(i))) for i, c in enumerate(obj['children'])])
    npcs = WT.npc_holders({t: (XTS_centre(fp[f'subarea_{t}'][1]), (400, 400)) for t in ('t02', 'c01')})['towns']
    files_by_name = {Path(p).name: p for p in tabs['_files']} if '_files' in tabs else {}
    template = next(s for g in spn_groups for s in g if re.fullmatch(r'id_spn_bd_\d{14}', s['id']))
    trows = tabs['transform'][2]
    tgroup = [x['root'] for x in trows['values']][0] if 'values' in trows else next(iter(trows.values()))
    new_files, serial = {}, 0
    for t in NEW_TOWNS:
        tris = fp[t][1]
        cx, cz = XTS_centre(tris)
        edge = max(math.dist((v[0], v[2]), (cx, cz)) for tri in tris for v in tri)
        holders = [h['xyz'] for h in npcs.get(t.split('_')[1], []) if h.get('xyz')]
        y_ref = statistics.median([h[1] for h in holders]) if holders else 60.0
        ring = [n for n, r in tr.items() if not town_of(r['Position']['X'], r['Position']['Z'])
                and r['Position']['Y'] > -500 and math.dist((r['Position']['X'], r['Position']['Z']), (cx, cz)) <= edge + 300]
        by_obj = {o['objectName']: s for g in spn_groups for s in g for o in s['appearanceSpawnerObjectInfoList'] or []}
        pool = {}
        for n in ring:
            for e in (by_obj.get(n) or {}).get('encountDataInfoList') or []:
                if ok_entry(e['encountDataId'], enc, 'land'):
                    pool.setdefault(e['encountDataId'], e)
        if not pool:
            print(t, 'no calm small land species in the surroundings')
            continue
        cands = []
        for gx in range(int(cx - edge), int(cx + edge), 10):
            for gz in range(int(cz - edge), int(cz + edge), 10):
                if not XWT.inside(tris, gx, gz) or math.dist((gx, gz), (cx, cz)) < 0.55 * edge:
                    continue
                if any(math.dist((gx, gz), (h[0], h[2])) <= 6 for h in holders):
                    continue
                ok, y = walk_ok(gx, gz, y_ref)
                if ok:
                    cands.append((gx, y, gz))
        want = target_b[t]
        step = max(1.0, len(cands) / want) if want else 1
        chosen = [cands[int(i * step)] for i in range(min(want, len(cands)))]
        if not chosen:
            print(t, 'no walkable outskirts candidate')
            continue
        objs, by_tile = [], defaultdict(list)
        for (x, y, z) in chosen:
            serial += 1
            nm = f'spn_bt_{serial:014d}'
            assert len(nm) == len(DONOR)
            o = clone(donor, nm)
            o['payload'] = o['payload'].replace(DONOR.encode(), nm.encode()).replace(dxyz, pack('<3f', x, y, z))
            tile = f'{math.floor(x / 500):02}{math.floor(-z / 500):02}'
            by_tile[tile].append(o)
            tgroup.append({'Name': nm, 'Position': {'X': f32(x), 'Y': f32(y), 'Z': f32(z)},
                           'Rotation': {'X': 0.0, 'Y': 0.0, 'Z': 0.0}, 'AttachTransformEnable': False})
            tr[nm] = tgroup[-1]
            row = deepcopy(template)
            row['id'] = f'id_{nm}'
            row['appearanceSpawnerObjectInfoList'] = [dict(template['appearanceSpawnerObjectInfoList'][0], objectName=nm,
                                                          appearanceInfo={'minCount': 1, 'maxCount': 1})]
            row['encountDataInfoList'] = [dict(e, maxCount=1) for e in pool.values()]
            spn_groups[0].append(row)
            tot = sum(e['weight'] for e in pool.values()) or 1
            for e in pool.values():
                per_town[t][name(enc, e['encountDataId'])] += e['weight'] / tot
        for tile, objlist in by_tile.items():
            label = f'{ZONE}_pokemon_spawner_x{t.split("_")[1]}{tile}'
            body = scenes.write(dict(leaf, label=label, objects=objlist, deps=[]))
            assert scenes.parse(body)['label'] == label
            for suffix in ('', '_0'):
                new_files[f'{BASE}/{label}_/{label}{suffix}.trscn'] = body
            group = f'{ZONE}_pokemon_spawner_t{tile}'
            link = f'../{label}_/{label}.trscn'
            for suffix in ('', '_0'):
                logical = f'{BASE}/{group}_/{group}{suffix}.trscn'
                src = SRC / 'romfs' / logical
                assert src.exists(), f'{logical}: tile group missing (no SV spawner in tile {tile})'
                g = scenes.parse(new_files.get(logical) or src.read_bytes())
                g['objects'].append(scenes.subscene(link))
                g['deps'].append(link)
                gb = scenes.write(g)
                assert scenes.parse(gb) == g, 'tile group round trip'
                new_files[logical] = gb
        print(t, 'cloned', len(chosen), 'spawners', {k: len(v) for k, v in by_tile.items()})
    return new_files


def write_layer(v, tabs, extra_files, meta, files):
    out = PRIV / f'xt-wild-paldea-03{v.lower()}'
    assert not out.exists(), f'{out} exists'
    bodies = {}
    for k in ('spawner', 'transform'):
        p, sch, tree = tabs[k]
        body = encode(sch, tree)
        assert sch.decode(body, enum_names=False) == tree, f'{k} round trip'
        bodies[p] = body
    bodies.update(extra_files)
    rows = {}
    for logical in sorted(set(files) | set(bodies)):
        t = out / 'romfs' / logical
        t.parent.mkdir(parents=True, exist_ok=True)
        if logical in bodies:
            t.write_bytes(bodies[logical])
            rows[logical] = {'sha256': sha256(bodies[logical]).hexdigest(), 'bytes': len(bodies[logical])}
        else:
            os.link(SRC / 'romfs' / logical, t)
            rows[logical] = files[logical]
    (out / f'{out.name}.json').write_text(json.dumps({**meta, 'src': 'XT_town_variants.py', 'variant': v, 'files': rows,
        'note': f'xt-wild-paldea-02 + town variant {v} (proposal). Never stack with other xt-wild layers.'}, indent=0))
    print(out)


if __name__ == '__main__':
    a = sys.argv[1:]
    cm = int(a[a.index('--height') + 1]) if '--height' in a else 100
    vs = [x for x in a if x in ('A', 'B', 'C')] or ['A', 'B', 'C']
    main(vs, cm)
