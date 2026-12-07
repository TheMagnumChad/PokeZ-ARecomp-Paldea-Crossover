"""XT round 12: private/xt-wild-paldea-03 = -02 with town spawns per the lead's working rule (a PROPOSAL for the user).

Inside BB town footprints (subarea_t01..t09, c01..c03; not Poco Path r01, squad bases, trails, passages):
  * only SV's own spawn points (no new points: a new point needs cloned spawner sphere objects in the leaf scenes,
    i.e. a scene edit; towns left without points are listed, not filled),
  * a point is kept if XU_ground finds a walkable (< 45 deg) dry surface (y > 26.6) at its authored height and it is
    > 20 m from the town's Pokemon Center marker (SP fly rows, POKECEN); the 144 -02 sank in SV no-spawn towns are
    restored on the same test (Y + 1000),
  * density ~1/4 of the surroundings (objects per m2 within 300 m of the town, outside the footprint); extra town
    points are sunk evenly,
  * species: the point's own SV/Compass entries whose Violet player_reaction (W16 table sv_features) is not aggressive
    (BT_BATTLE_*, EXCL_CHASE, EXCL_HEADLONG); a town point whose entries are all aggressive is sunk. Town points are
    split into their own spawner rows (same counts), so the outside pool is unchanged. Size ("small") is NOT applied:
    Violet's personal_array has no reflection schema in the dump (no sourced height); pending.
Everything counts toward the same cap (40). Output: the layer + D:/Games/Paldea/temp/xt/town-spawns.tsv.
Usage: XT_wild_towns.py build | --check
"""
import json, math, os, re, struct, sys
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402
import XT_wild_town as XWT  # noqa: E402
from W9_flat_write import encode  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC, OUT = PRIV / 'xt-wild-paldea-02', PRIV / 'xt-wild-paldea-03'
TOWNS = {f'subarea_t0{i}' for i in range(1, 10)} | {'subarea_c01', 'subarea_c02', 'subarea_c03'}
AGGRESSIVE = re.compile(r'^(BT_BATTLE_|EXCL_CHASE|EXCL_HEADLONG)')
f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]  # noqa: E731


def footprints():
    d = json.loads((PRIV / 'chatgpt/BB/map-travel-01/host/place.json').read_text())
    out = {}
    def walk(o):
        if isinstance(o, dict):
            if o.get('id') in TOWNS and o.get('triangles_xyz'):
                out[o['id']] = (o.get('text'), o['triangles_xyz'])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    return out


def area_m2(tris):
    return sum(abs((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])) / 2 for a, b, c in tris)


def build(write=True):
    import XU_ground
    fp = footprints()
    centres = {k: (sum(v[0] for t in tris for v in t) / (3 * len(tris)), sum(v[2] for t in tris for v in t) / (3 * len(tris)))
               for k, (_, tris) in fp.items()}
    rows = json.loads((PRIV / 'chatgpt/SP/fly-03/host/fly_rows.json').read_text())['rows']
    pcs = [(r['marker_xyz'][0], r['marker_xyz'][2]) for r in rows if r['kind'] == 'POKECEN' and r['area'] == 'p1_wrlv']
    beh = json.loads((PRIV / 'w16/behavior/W16-behavior-table-01.json').read_text())['table']
    inv = {v: int(k) for k, v in json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map'].items()}
    keys = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    meta = json.loads((SRC / 'xt-wild-paldea-02.json').read_text())
    files, trees, schemas, paths = meta['files'], {}, {}, {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
                 ('encount', 'encount_data_array.bin')):
        paths[k], = [p for p in files if p.endswith('/' + n)]
        schemas[k], _, _ = w5r.table(k)
        trees[k] = schemas[k].decode((SRC / 'romfs' / paths[k]).read_bytes(), enum_names=False)
    tr = {r['Name']: r for r in w5r.rows_of(trees['transform']) if r['Name'].startswith('spn_b')}
    enc = {r['id']: (r['devNo'], r['formNo']) for r in w5r.rows_of(trees['encount'])}
    def town_of(x, z):
        for k, (_, tris) in fp.items():
            if XWT.inside(tris, x, z):
                return k
        return None
    def calm(eid):
        d, f = enc.get(eid, (0, 0))
        b = beh.get(f'{inv.get(d, d)}-{f}') or beh.get(f'{inv.get(d, d)}-0') or {}
        return not AGGRESSIVE.match(str((b.get('sv_features') or {}).get('player_reaction') or 'BT_'))
    # town membership and surroundings density
    town_pts, around = defaultdict(list), defaultdict(int)
    for name, r in tr.items():
        p = r['Position']
        x, y, z = p['X'], p['Y'], p['Z']
        t = town_of(x, z)
        if t:
            town_pts[t].append(name)
        else:
            for k, (cx, cz) in centres.items():
                if math.dist((x, z), (cx, cz)) <= 300:
                    around[k] += 1
    report, keep = {}, set()
    for t, names in town_pts.items():
        ok = []
        for n in names:
            p = tr[n]['Position']
            y0 = p['Y'] + 1000.0 if p['Y'] < -500 else p['Y']
            y, status = XU_ground.snap(p['X'], p['Z'], y0)
            if status == 'collider' and y > 26.6 and all(math.dist((p['X'], p['Z']), c) > 20 for c in pcs):
                ok.append((n, y0))
        ring = math.pi * 300 ** 2 - area_m2(fp[t][1])
        target = max(1, round(area_m2(fp[t][1]) * around[t] / max(ring, 1) / 4)) if around[t] else 0
        step = max(1, len(ok) / target) if target else 1
        chosen = [ok[int(i * step)] for i in range(min(target, len(ok)))]
        keep |= {n for n, _ in chosen}
        report[t] = {'name': fp[t][0], 'sv_points': len(names), 'walkable': len(ok), 'target': target, 'kept': len(chosen)}
        for n, y0 in chosen:
            tr[n]['Position']['Y'] = f32(y0)
        for n in names:
            if n not in {c for c, _ in chosen} and tr[n]['Position']['Y'] > -500:
                tr[n]['Position']['Y'] = f32(tr[n]['Position']['Y'] - 1000.0)
    # split town objects into calm-only spawner rows
    town_obj = {n for ns in town_pts.values() for n in ns}
    species = defaultdict(lambda: defaultdict(float))
    for g in [x['root'] for x in trees['spawner']['values']] if 'values' in trees['spawner'] else [next(iter(trees['spawner'].values()))]:
        new = []
        for s in g:
            objs = s['appearanceSpawnerObjectInfoList'] or []
            tin = [o for o in objs if o['objectName'] in keep]
            if not tin:
                new.append(s)
                continue
            tin_names = {o['objectName'] for o in tin}
            out = [o for o in objs if o['objectName'] not in tin_names]
            ents = [e for e in s['encountDataInfoList'] or [] if calm(e['encountDataId'])]
            if out:
                base = deepcopy(s)
                base['appearanceSpawnerObjectInfoList'] = out
                base['id'] = f"id_{base['appearanceSpawnerObjectInfoList'][0]['objectName']}"
                new.append(base)
            if ents:
                ts = deepcopy(s)
                ts['appearanceSpawnerObjectInfoList'] = tin
                ts['id'] = f"id_{tin[0]['objectName']}"
                ts['encountDataInfoList'] = [dict(e, maxCount=len(tin) * max((o.get('appearanceInfo') or {}).get('maxCount') or 1 for o in tin)) for e in ents]
                new.append(ts)
                t = town_of(tr[tin[0]['objectName']]['Position']['X'], tr[tin[0]['objectName']]['Position']['Z'])
                tot = sum(e['weight'] for e in ents) or 1
                cap = sum((o.get('appearanceInfo') or {}).get('maxCount') or 1 for o in tin)
                for e in ents:
                    d, f = enc[e['encountDataId']]
                    species[t][keys.get(str(inv.get(d, d)), {}).get('name', str(d))] += cap * e['weight'] / tot
            else:
                for o in tin:                     # all entries aggressive: no town spawn here (kept in a sunk row)
                    tr[o['objectName']]['Position']['Y'] = f32(tr[o['objectName']]['Position']['Y'] - 1000.0)
                sunk = deepcopy(s)
                sunk['appearanceSpawnerObjectInfoList'] = tin
                sunk['id'] = f"id_{tin[0]['objectName']}"
                new.append(sunk)
        assert sorted(o['objectName'] for r in g for o in r['appearanceSpawnerObjectInfoList'] or []) == \
            sorted(o['objectName'] for r in new for o in r['appearanceSpawnerObjectInfoList'] or []), 'objects changed'
        assert len({r['id'] for r in new}) == len(new), 'duplicate ids'
        g[:] = new
    lines = ['town\tname\tsv_points\twalkable_dry\ttarget_quarter_density\tkept\texpected_alive_in_town_at_cap40\tspecies']
    for t in sorted(report, key=lambda k: (k not in ('subarea_t01', 'subarea_t02', 'subarea_c01'), k)):
        r = report[t]
        mix = species.get(t, {})
        total = sum(mix.values())
        scale = min(1.0, 40 / total) if total else 0
        lines.append(f"{t}\t{r['name']}\t{r['sv_points']}\t{r['walkable']}\t{r['target']}\t{r['kept']}\t{total * scale:.1f}\t"
                     + ', '.join(f'{k} {v * scale:.1f}' for k, v in sorted(mix.items(), key=lambda kv: -kv[1])[:8]))
    for t in sorted(TOWNS - set(report)):
        lines.append(f"{t}\t{fp.get(t, ('?',))[0]}\t0\t0\t-\t0\t0\t(no SV spawn point in the footprint: needs new spawner objects)")
    Path('D:/Games/Paldea/temp/xt/town-spawns.tsv').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines[:6]))
    if not write:
        return
    assert not OUT.exists(), f'{OUT} exists'
    new_files = {}
    for k in ('spawner', 'transform'):
        body = encode(schemas[k], trees[k])
        assert schemas[k].decode(body, enum_names=False) == trees[k], f'{k} round trip'
        new_files[paths[k]] = body
    rows_out = {}
    for logical, m in files.items():
        t = OUT / 'romfs' / logical
        t.parent.mkdir(parents=True, exist_ok=True)
        if logical in new_files:
            t.write_bytes(new_files[logical])
            rows_out[logical] = {'sha256': sha256(new_files[logical]).hexdigest(), 'bytes': len(new_files[logical])}
        else:
            os.link(SRC / 'romfs' / logical, t)
            rows_out[logical] = m
    (OUT / 'xt-wild-paldea-03.json').write_text(json.dumps({**meta, 'src': 'XT_wild_towns.py', 'files': rows_out,
        'towns': report, 'note': 'xt-wild-paldea-02 + town spawns (proposal: calm species, quarter density, walkable, '
                                 '> 20 m from Pokemon Centers). Never stack with other xt-wild layers.'}, indent=0))
    print(OUT / 'xt-wild-paldea-03.json')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--check']:
        build(write=False)
    elif a == ['build']:
        build()
    else:
        raise SystemExit(__doc__)
