"""XT round 15: private/xt-city-spawns-02 = xt-wild-paldea-02 + Z-A-style city spawns placed by HABIT on real town
features (Cabo Poco, Los Platos, Mesagoza), with readable maps. Static; proposal, unmounted.

Town geometry: a raster (CELL m) from XU_ground.surfaces over each footprint: ground = lowest walkable surface,
top = highest surface. Cell classes: building (top >= ground + 3 m or no walkable ground under a high top), water
(no surface at all: sea, river, fountain basin), slope (ground slope to a neighbour > 15 deg: stairs/ramps, excluded),
raised (flat walkable 0.5..2.5 m above the 6 m neighbourhood minimum: planters, low walls, steps tops), wall-edge
(walkable 1.5..3.5 m from a building: along walls; < 1.5 m excluded as doorway/eave band), open (> 6 m from any
building: plazas and street middles), tree (VY's SV tree points, TREE_ROOT). Water-edge = walkable within 3 m of water.
Habits (kind -> features, first that has room). Stock Lumiose (za-city-spawns.tsv) measured: share raised vs street per
kind (only height is measurable there: no Lumiose collider index); the wall/tree/plaza preferences are the lead's habit
list applied to SV geometry (stated, not measured):
  small birds   raised (ledges, planters), open (plaza edge 6-10 m from walls), tree
  small mammals wall-edge (along walls, alley ends), tree
  bugs, flowers raised (planters, flowerbeds), tree, wall-edge
  water         water-edge (fountains, canals, sea)
  rain          wall-edge, raised
Stock ground-level shares: raised share overall = stock raised / (street + raised + water); aggressive share = stock
Warlike share among ground-level entries with a Z-A temperament. Each spot draws calm or aggressive species to keep that
share; spots within 40 m of a Center or 25 m of the footprint edge (entrances) take calm species only.
Outputs: the layer, D:/Games/Paldea/temp/xt/city2-<town>.tsv and city2-<town>.png. Usage: XT_city_spawns2.py
"""
import csv, json, math, random, statistics, sys
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from struct import pack

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as scenes  # noqa: E402
import W5R_build as w5r  # noqa: E402
import XT_city_spawns as C1  # noqa: E402
import XT_town_variants as TV  # noqa: E402
import XT_wild_town as XWT  # noqa: E402
import XT_wild_towns as XTS  # noqa: E402

PRIV, T = C1.PRIV, C1.T
OUT_NAME = 'xt-city-spawns-03'   # round 16: alleys + night ghosts (regional pools)
CELL = {'subarea_t01': 2.0, 'subarea_t02': 2.0, 'subarea_c01': 3.0}
HABITS = {'small birds': ('raised', 'open', 'tree'), 'small mammals': ('wall', 'tree'),
          'bugs': ('raised', 'tree', 'wall'), 'flowers & park': ('raised', 'tree', 'wall'),
          'water': ('wateredge',), 'rain': ('wall', 'raised'), 'alley': ('alley',),
          'night ghosts': ('raised', 'street', 'wall')}   # Gastly in Lumiose: street 13, raised 4 (ground)
REGIONAL = ('alley', 'night ghosts')
EXCLUDE = {'Pawniard', 'Grimer'}            # user decision 2026-12-04 (all forms, everywhere)
# Rare Z-A-only species (in Z-A, not in SV/Compass Paldea), user decision 2026-12-04. Mechanism = stock's own rarer
# city spawns: a low-weight second entry on a spot (Lumiose: 95/5 on 26 spots, 90/10 on 22); here 95/5 -> ~5 % of a
# town's spawns. One rare partner per spot, from the spot's own kind, at stock's Lumiose levels.
RARE_SHARE = 0.05
RARE = {'small birds': ['Pidgey'], 'small mammals': ['Patrat', 'Bunnelby', 'Espurr', 'Pansage', 'Pansear', 'Panpour'],
        'flowers & park': ['Budew', 'Spritzee', 'Bellsprout', 'Swirlix'], 'bugs': ['Weedle', 'Kakuna', 'Spinarak'],
        'alley': ['Trubbish']}
   # pool = species SV/Compass places anywhere in Paldea, not only around the town


def stock_stats():
    rows = list(csv.DictReader(open(T / 'za-city-spawns.tsv', encoding='utf-8'), delimiter='\t'))
    g = [r for r in rows if r['where'] in ('street level', 'raised', 'near water')]
    raised = sum(r['where'] == 'raised' for r in g) / len(g)
    t = [r for r in g if r['temperament']]
    aggressive = sum(r['temperament'] == 'Warlike' for r in t) / len(t)
    per_kind = defaultdict(Counter)
    for r in g:
        per_kind[C1.ZA_KIND.get(r['species'])][r['where']] += 1
    return raised, aggressive, {k: round(v['raised'] / max(1, sum(v.values())), 2) for k, v in per_kind.items() if k}


def raster(tris, cell):
    import XU_ground
    xs = [v[0] for t in tris for v in t]; zs = [v[2] for t in tris for v in t]
    cells = {}
    for i in range(int((max(xs) - min(xs)) / cell) + 1):
        for j in range(int((max(zs) - min(zs)) / cell) + 1):
            x, z = min(xs) + i * cell, min(zs) + j * cell
            if not XWT.inside(tris, x, z):
                continue
            s = XU_ground.surfaces(x, z, 0.0, 400.0)
            top = max(s, default=None)                      # (height, normal_y) of the highest surface
            cells[i, j] = (x, z, top[0] if top else None, top[1] if top else None)
    return cells


def classify(cells, cell):
    """Top-surface model: water = no surface or every surface below the sea (27.1); building = a steep top surface
    (roof slope / wall top) or a flat top >= 3 m above the local street (20th percentile of tops within 12 m);
    otherwise the walkable top surface is the ground. cells[k][2] becomes the ground height."""
    cls = {}
    tops = {}
    for k, (x, z, top, ny) in cells.items():
        if top is None or top < 27.4:          # sea surface collider sits at ~27.0
            cls[k] = 'water'
        elif ny is not None and ny < 0.707:
            cls[k] = 'building'
        else:
            cls[k] = 'ground'
            tops[k] = top
    n12 = int(math.ceil(12 / cell))
    for k in [k for k, c in cls.items() if c == 'ground']:
        near = sorted(tops[(k[0] + a, k[1] + b)] for a in range(-n12, n12 + 1) for b in range(-n12, n12 + 1)
                      if (k[0] + a, k[1] + b) in tops)
        street = near[len(near) // 5]
        if tops[k] >= street + 3.0:
            cls[k] = 'building'
    for k in list(cells):
        x, z, top, ny = cells[k]
        cells[k] = (x, z, top if cls[k] == 'ground' else None, top)
    def ring(k, r):
        n = int(math.ceil(r / cell))
        return [(k[0] + a, k[1] + b) for a in range(-n, n + 1) for b in range(-n, n + 1)
                if (a or b) and math.hypot(a, b) * cell <= r and (k[0] + a, k[1] + b) in cells]
    feat = {}
    for k, c in cls.items():
        if c != 'ground':
            feat[k] = c
            continue
        x, z, g, _ = cells[k]
        nb = [cells[n][2] for n in ring(k, cell * 1.01) if cls[n] == 'ground']
        if any(abs(h - g) / cell > math.tan(math.radians(15)) for h in nb):
            feat[k] = 'slope'
            continue
        dist_b = min((math.hypot(n[0] - k[0], n[1] - k[1]) * cell for n in ring(k, 8) if cls[n] == 'building'), default=99)
        near_w = any(cls[n] == 'water' for n in ring(k, 3))
        lo = min((cells[n][2] for n in ring(k, 6) if cls[n] == 'ground'), default=g)
        side = lambda a, b: cls.get((k[0] + a, k[1] + b)) == 'building'  # noqa: E731
        walls4 = sum(side(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if (side(1, 0) and side(-1, 0)) or (side(0, 1) and side(0, -1)) or walls4 >= 3:
            feat[k] = 'alley'       # strip one cell wide between buildings (< ~4 m) or a dead end
        elif dist_b < 1.5:
            feat[k] = 'doorband'
        elif near_w:
            feat[k] = 'wateredge'
        elif 0.5 <= g - lo <= 2.5:
            feat[k] = 'raised'
        elif dist_b <= 3.5:
            feat[k] = 'wall'
        elif dist_b > 6:
            feat[k] = 'open' if dist_b <= 10 else 'streetmiddle'
        else:
            feat[k] = 'street'
    return feat


def main():
    raised_share, aggr_share, kind_raised = stock_stats()
    print('stock ground-level: raised share', round(raised_share, 2), 'aggressive share', round(aggr_share, 2), kind_raised)
    import AO_build_spawns as AO
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    from W12_spawn_conditions import VERSION_KEY
    import XT_wild_groups as XG
    donor_src = selected(expected='violet', fixture=True)
    with source_game(donor_src, compass_layer(donor_src, donor_src.edition, 'compass')) as g:
        points, roster = AO.regions(g, ('paldea',))[0]['paldea']
    keys = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    byname = {v['name']: int(k) for k, v in keys.items() if v.get('name')}
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    beh = json.loads((PRIV / 'w16/behavior/W16-behavior-table-01.json').read_text())['table']
    H = TV.heights()
    fp = XTS.footprints()
    fly = json.loads((PRIV / 'chatgpt/SP/fly-03/host/fly_rows.json').read_text())['rows']
    pcs = [(r['marker_xyz'][0], r['marker_xyz'][2]) for r in fly if r['kind'] == 'POKECEN' and r['area'] == 'p1_wrlv']
    vy = list(csv.DictReader(open('D:/Games/Paldea/temp/vy/action-points.tsv', encoding='utf-8'), delimiter='\t'))
    meta = json.loads((PRIV / 'xt-wild-paldea-02/xt-wild-paldea-02.json').read_text())
    files = meta['files']
    tabs = {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
                 ('encount', 'encount_data_array.bin')):
        p, = [x for x in files if x.endswith('/' + n)]
        sch, _, _ = w5r.table(k)
        tabs[k] = (p, sch, sch.decode((PRIV / 'xt-wild-paldea-02/romfs' / p).read_bytes(), enum_names=False))
    spn_groups = [x['root'] for x in tabs['spawner'][2]['values']]
    import re
    spn_home = next(g for g in spn_groups if any(re.fullmatch(r'id_spn_bd_\d{14}', s['id']) for s in g))
    template_spn = next(s for s in spn_home if re.fullmatch(r'id_spn_bd_\d{14}', s['id']))
    tgroup = next(g['root'] for g in tabs['transform'][2]['values'] if any(r['Name'].startswith('spn_bd_') for r in g['root']))
    egroup = next(g['root'] for g in tabs['encount'][2]['values'] if any(e['id'].startswith('ect_bd_') for e in g['root']))
    template_enc = next(e for e in egroup if e['id'].startswith('ect_bd_'))
    _, sp_stock, _ = w5r.table('spawner')
    rain_cond = next(r['activationCondition'] for r in w5r.rows_of(sp_stock) if r['id'].startswith('id_spn_outzone')
                     and 'weather_condition' in json.dumps(r.get('activationCondition')) and 'flag_' not in json.dumps(r.get('activationCondition')))
    night_cond = next(r['activationCondition'] for r in w5r.rows_of(sp_stock) if r['id'].startswith('id_spn_outzone')
                      and 'time_night_condition' in json.dumps(r.get('activationCondition')) and 'flag_' not in json.dumps(r.get('activationCondition')))
    leaf = scenes.parse(w5r.read_stock_scenes()['pokemon_spawner'])
    donor, = [o for o in leaf['objects'] if pack('<I', len(TV.DONOR)) + TV.DONOR.encode() in o['payload']]
    dt = next(r for r in w5r.rows_of(w5r.table('transform')[1]) if r['Name'] == TV.DONOR)
    dxyz = pack('<3f', *(dt['Position'][a] for a in 'XYZ'))
    def clone(obj, nm, branch=()):
        return dict(obj, id=scenes.object_id(nm, *branch) if obj['id'] is not None else None,
                    children=[clone(c, nm, (*branch, str(i))) for i, c in enumerate(obj['children'])])
    enc_ids, new_files, serial = {}, {}, 0
    za_lv = {}
    for r_ in csv.DictReader(open(T / 'za-city-spawns.tsv', encoding='utf-8'), delimiter='	'):
        lo_, hi_ = (int(v) for v in r_['levels'].split('-'))
        a_, b_ = za_lv.get(r_['species'], (lo_, hi_))
        za_lv[r_['species']] = (min(a_, lo_), max(b_, hi_))
    rare_of = {}
    rng = random.Random(15)
    def temper(sp):
        dev = byname[sp]
        return (beh.get(f'{dev}-0') or {}).get('temperament') or 'Gentle'
    for t, code in C1.TOWNS.items():
        name, tris = fp[t]
        cx, cz = TV.XTS_centre(tris)
        pool = json.loads((T / f'pool-{t}.json').read_text())
        areas, local = pool['areas'], set(pool['species'])
        paldea = {r['devid'] for r in roster if r['versiontable'][VERSION_KEY['violet']]}
        def ok_sp(sp, regional=False):
            dev = byname.get(sp)
            if sp in EXCLUDE or dev is None or (dev not in paldea if regional else sp not in local) or (H.get((remap.get(str(dev), dev), 0)) or 999) >= 100:
                return False
            forms = {r['formno'] for r in roster if r['devid'] == dev and r['versiontable'][VERSION_KEY['violet']]
                     and (regional or set(int(a) for a in r['area'].replace('.', ',').split(',') if a) & set(areas))}
            return any(XG.present(remap.get(str(dev), dev), f, dev) for f in (forms or {0}))
        kinds = {k: [s for s in za + sv if ok_sp(s, k in REGIONAL)] for k, (za, sv, _, _) in C1.KINDS.items()}
        kinds = {k: v for k, v in kinds.items() if v}
        cell = CELL[t]
        cells = raster(tris, cell)
        feat = classify(cells, cell)
        for r in vy:
            if r['town'] == name and r['PointType'] == 'TREE_ROOT':
                k = (round((float(r['x']) - min(c[0] for c in cells.values())) / cell),
                     round((float(r['z']) - min(c[1] for c in cells.values())) / cell))
                if feat.get(k) not in (None, 'building', 'water'):
                    feat[k] = 'tree'
        target = round(XTS.area_m2(tris) / 1e4 * C1.DENSITY_PER_HA)
        shares = C1.stock_shares()
        w = {k: shares.get(k, 0.02) for k in kinds}
        tot = sum(w.values())
        quota = {k: max(1, round(target * v / tot)) for k, v in w.items()}
        def far_ok(k, used):
            x, z = cells[k][0], cells[k][1]
            return all(math.dist((x, z), u) >= 8 for u in used) and all(math.dist((x, z), c) > 20 for c in pcs)
        used, table = [], []
        by_feat = defaultdict(list)
        for k, f in feat.items():
            by_feat[f].append(k)
        for f in by_feat:
            rng.shuffle(by_feat[f])
        e6 = int(math.ceil(12 / cell))
        edge_cells = {k for k in feat if any((k[0] + a, k[1] + b) not in cells for a in (-e6, 0, e6) for b in (-e6, 0, e6))}
        aggr_left = round(target * aggr_share)            # stock share of aggressive ground spots, per town
        for kind, n in sorted(quota.items(), key=lambda kv: -kv[1]):
            habits = HABITS.get(kind, ('wall',))
            n_raised = round(n * kind_raised.get(kind, raised_share)) if 'raised' in habits else 0
            plan = [('raised', n_raised)] + [('other', n - n_raised)]
            others = [h for h in habits if h != 'raised'] or ['wall']
            for part, quota_n in plan:
                placed, pools = 0, ([by_feat.get('raised', [])] if part == 'raised' else [by_feat.get(h, []) for h in others])
                idx = [0] * len(pools)
                while placed < quota_n and any(idx[q] < len(pools[q]) for q in range(len(pools))):
                    for q in range(len(pools)):              # round-robin over the kind's other habits
                        while idx[q] < len(pools[q]) and placed < quota_n:
                            k = pools[q][idx[q]]
                            idx[q] += 1
                            if not far_ok(k, used):
                                continue
                            x, z, g, _ = cells[k]
                            near_entry = (k in edge_cells) or any(math.dist((x, z), c) <= 40 for c in pcs)
                            calm = [s_ for s_ in kinds[kind] if temper(s_) != 'Warlike']
                            aggr = [s_ for s_ in kinds[kind] if temper(s_) == 'Warlike']
                            if aggr and not near_entry and aggr_left > 0:
                                pick, aggr_left = aggr, aggr_left - 1
                            else:
                                pick = calm or aggr
                            used.append((x, z))
                            table.append((kind, feat[k], round(x, 1), round(g, 1), round(z, 1), pick))
                            placed += 1
                            break
        objs_by_tile = defaultdict(list)
        for kind, hab, x, y, z, sps in table:
            serial += 1
            nm = f'spn_cu_{serial:014d}'
            o = clone(donor, nm)
            o['payload'] = o['payload'].replace(TV.DONOR.encode(), nm.encode()).replace(dxyz, pack('<3f', x, y, z))
            objs_by_tile[f'{math.floor(x / 500):02}{math.floor(-z / 500):02}'].append(o)
            tgroup.append({'Name': nm, 'Position': {'X': TV.f32(x), 'Y': TV.f32(y), 'Z': TV.f32(z)},
                           'Rotation': {'X': 0.0, 'Y': 0.0, 'Z': 0.0}, 'AttachTransformEnable': False})
            ents = []
            for sp in sps:
                dev = byname[sp]
                rows = [r for r in roster if r['devid'] == dev and r['versiontable'][VERSION_KEY['violet']]
                        and set(int(a) for a in r['area'].replace('.', ',').split(',') if a) & set(areas)]
                lo = min((r['minlevel'] for r in rows), default=5); hi = max((r['maxlevel'] for r in rows), default=lo + 3)
                form = next((r['formno'] for r in rows if XG.present(remap.get(str(dev), dev), r['formno'], dev)), 0)
                eid = f'ect_cu_{dev:04}_{form:02}_{lo:02}_{hi:02}'
                if eid not in enc_ids:
                    e = deepcopy(template_enc)
                    e.update(id=eid, devNo=remap.get(str(dev), dev), formNo=form, minLevel=lo, maxLevel=hi, sex=-1,
                             oyabunProbability=0.0, oyabunAdditionalLevel=0)
                    egroup.append(e)
                    enc_ids[eid] = e
                ents.append(dict(template_spn['encountDataInfoList'][0], encountDataId=eid, weight=10, maxCount=1))
            rare_pick = None
            rares = [r_ for r_ in RARE.get(kind, []) if r_ in za_lv and (H.get((byname.get(r_, 0), 0)) or 999) < 100]
            if rares:
                rare_pick = rng.choice(rares)
                dev = byname[rare_pick]
                lo, hi = za_lv[rare_pick]
                eid = f'ect_cr_{dev:04}_00_{lo:02}_{hi:02}'
                if eid not in enc_ids:
                    e = deepcopy(template_enc)
                    e.update(id=eid, devNo=dev, formNo=0, minLevel=lo, maxLevel=hi, sex=-1,
                             oyabunProbability=0.0, oyabunAdditionalLevel=0)
                    egroup.append(e)
                    enc_ids[eid] = e
                w_main = sum(e_['weight'] for e_ in ents)
                ents.append(dict(template_spn['encountDataInfoList'][0], encountDataId=eid,
                                 weight=max(1, round(w_main * RARE_SHARE / (1 - RARE_SHARE))), maxCount=1))
            rare_of[(x, z)] = rare_pick
            row = deepcopy(template_spn)
            row['id'] = f'id_{nm}'
            row['coolTimeInfo'] = {'condition': 2, 'time': 300.0}
            row['appearanceSpawnerObjectInfoList'] = [dict(template_spn['appearanceSpawnerObjectInfoList'][0], objectName=nm,
                                                          appearanceInfo={'minCount': 1, 'maxCount': 1})]
            row['encountDataInfoList'] = ents
            if kind == 'rain':
                row['activationCondition'] = rain_cond
            elif kind == 'night ghosts':
                row['activationCondition'] = night_cond
            spn_home.append(row)
        for tile, objlist in objs_by_tile.items():
            label = f'{TV.ZONE}_pokemon_spawner_z{code}{tile}'
            body = scenes.write(dict(leaf, label=label, objects=objlist, deps=[]))
            for sfx in ('', '_0'):
                new_files[f'{TV.BASE}/{label}_/{label}{sfx}.trscn'] = body
            group = f'{TV.ZONE}_pokemon_spawner_t{tile}'
            link = f'../{label}_/{label}.trscn'
            for sfx in ('', '_0'):
                logical = f'{TV.BASE}/{group}_/{group}{sfx}.trscn'
                src = PRIV / 'xt-wild-paldea-02/romfs' / logical
                assert src.exists(), logical
                gsc = scenes.parse(new_files.get(logical) or src.read_bytes())
                gsc['objects'].append(scenes.subscene(link))
                gsc['deps'].append(link)
                gb = scenes.write(gsc)
                assert scenes.parse(gb) == gsc
                new_files[logical] = gb
        (T / f'city2-{code}.tsv').write_text('kind\tfeature\tx\ty\tz\tspecies (temperament)\trare Z-A-only (5 %)\n' + '\n'.join(
            f"{k}\t{h}\t{x}\t{y}\t{z}\t{', '.join(f'{s} ({temper(s)})' for s in sps)}\t{rare_of.get((x, z)) or ''}" for k, h, x, y, z, sps in table) + '\n',
            encoding='utf-8')
        fc = Counter(feat.values())
        ag = sum(any(temper(s) == 'Warlike' for s in sps) for *_, sps in table) / max(1, len(table))
        print(name, 'spots', len(table), 'target', target, 'by feature', dict(Counter(h for _, h, *_ in table)),
              'aggressive spots', round(ag, 2), '| town cells', dict(fc))
        draw(name, code, cells, feat, cell, table, pcs, fly, tris)
    C1.write_city_layer.__globals__['OUT_NAME'] = OUT_NAME
    C1.write_city_layer(tabs, new_files, meta, files)


def draw(name, code, cells, feat, cell, table, pcs, fly, tris):
    from PIL import Image, ImageDraw
    xs = [c[0] for c in cells.values()]; zs = [c[1] for c in cells.values()]
    x0, x1, z0, z1 = min(xs) - 15, max(xs) + 15, min(zs) - 15, max(zs) + 15
    W = 1000
    s = W / max(x1 - x0, z1 - z0)
    img = Image.new('RGB', (W, W + 150), (250, 250, 247))
    d = ImageDraw.Draw(img)
    P = lambda x, z: ((x - x0) * s, (z1 - z) * s)  # noqa: E731  north (+z) up
    colours = {'building': (120, 115, 110), 'water': (120, 170, 230), 'slope': (205, 195, 170), 'raised': (215, 190, 140),
               'wall': (232, 228, 215), 'street': (238, 236, 228), 'streetmiddle': (238, 236, 228), 'open': (240, 238, 222),
               'doorband': (225, 220, 205), 'wateredge': (200, 225, 240), 'tree': (120, 180, 110)}
    for (i, j), (x, z, g, top) in cells.items():
        px, py = P(x, z)
        r = cell * s / 2 + 0.5
        d.rectangle([px - r, py - r, px + r, py + r], fill=colours.get(feat.get((i, j)), (240, 240, 240)))
    kc = {'small birds': (30, 110, 220), 'flowers & park': (230, 80, 160), 'small mammals': (200, 120, 30),
          'bugs': (40, 150, 40), 'alley': (120, 80, 160), 'night ghosts': (60, 40, 90), 'rain': (0, 160, 160),
          'water': (0, 70, 190)}
    for c in pcs:
        px, py = P(*c)
        if 0 <= px <= W and 0 <= py <= W:
            d.ellipse([px - 9, py - 9, px + 9, py + 9], outline=(220, 0, 0), width=4)
            d.text((px + 11, py - 6), 'Pokemon Center', fill=(200, 0, 0))
    marks = [(r['name'], r['marker_xyz'][0], r['marker_xyz'][2]) for r in fly if r['area'] == 'p1_wrlv' and r['kind'] != 'POKECEN']
    if code == 't01':
        marks.append(('court (Nemona battle)', 2521.1, -729.3))
    cx, cz = TV.XTS_centre(tris)
    if code == 'c01':
        marks.append(('central area (approx.)', cx, cz))
    for label, x, z in marks:
        px, py = P(x, z)
        if 0 <= px <= W and 0 <= py <= W:
            d.polygon([(px, py - 7), (px - 6, py + 5), (px + 6, py + 5)], fill=(0, 0, 0))
            d.text((px + 8, py - 6), label, fill=(0, 0, 0))
    for idx, (k, h, x, y, z, sps) in enumerate(table, 1):
        px, py = P(x, z)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=kc.get(k, (0, 0, 0)), outline=(0, 0, 0))
        d.text((px + 7, py + 2), str(idx), fill=(40, 40, 40))
    # scale bar + north arrow
    m50 = 50 * s
    d.rectangle([20, W - 30, 20 + m50, W - 24], fill=(0, 0, 0)); d.text((20, W - 46), '50 m', fill=(0, 0, 0))
    d.polygon([(W - 40, 20), (W - 50, 45), (W - 30, 45)], fill=(0, 0, 0)); d.text((W - 44, 48), 'N', fill=(0, 0, 0))
    y0 = W + 8
    d.text((10, y0), f'{name}: {len(table)} city Pokemon spots (numbers = rows in city2-{code}.tsv)', fill=(0, 0, 0))
    leg = [('building', colours['building']), ('water', colours['water']), ('raised (planters, low walls, steps)', colours['raised']),
           ('stairs / ramps (no spots)', colours['slope']), ('tree base', colours['tree']), ('walkable', colours['street'])]
    for i, (lbl, c) in enumerate(leg):
        d.rectangle([10 + (i % 3) * 330, y0 + 24 + (i // 3) * 22, 24 + (i % 3) * 330, y0 + 38 + (i // 3) * 22], fill=c, outline=(0, 0, 0))
        d.text((30 + (i % 3) * 330, y0 + 24 + (i // 3) * 22), lbl, fill=(0, 0, 0))
    for i, (lbl, c) in enumerate(kc.items()):
        d.ellipse([10 + (i % 4) * 245, y0 + 72 + (i // 4) * 22, 24 + (i % 4) * 245, y0 + 86 + (i // 4) * 22], fill=c, outline=(0, 0, 0))
        d.text((30 + (i % 4) * 245, y0 + 72 + (i // 4) * 22), lbl, fill=(0, 0, 0))
    img.save(T / f'city2-{code}.png')


if __name__ == '__main__':
    main()
