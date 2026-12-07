"""XT round 36: owner-defined wild spawns for the W18 custom Pokemon (W18-CUSTOM-POKEMON.json), which had none.
Owner rules:
  (a) the three custom paradoxes 881 Rushing Currents, 882 Gnawing Vines, 883 Restless Sparks appear wherever SV's
      paradoxes appear (Area Zero), each weighted like one existing paradox at that point (PARADOX_WEIGHT_FACTOR);
  (b) Mosslax (143-1) replaces 0.5 % of ALL Timeless Woods (Kitakami) wild spawns (MOSSLAX_SHARE);
  (c) Decorator Smeargle (235-1) replaces 0.5 % of Smeargle spawns in every region (DECORATOR_SHARE; the W18 file's
      spawn_share 0.02 is superseded by the owner's 0.5 %).
Replacement in Z-A tables (weights only; int32, relative per spawner): every replaced spawner entry e keeps its row
with weight e*(1/share - 1) = 199e and gets a SHADOW entry, weight e, identical in every other field (time, weather,
activation flags, aiInfo, maxCount, additionalLevel), pointing at a cloned encount row (same levels, held item, drops,
alpha odds; devNo/formNo set to the custom form; wazaList cleared so the custom form uses its own level-up moves).
Under ANY set of active entries the custom share is sum(e)/sum(200e) = 1/200 exactly, at every point, time and
weather (assumes the spawner picks among active entries in proportion to weight, as SV/Z-A weights read; INFERRED).
Behaviour: W16 wild_single records 0143_01_00 == 0143_00_00 (Snorlax), 0235_01_00 == 0235_00_00 (Smeargle),
0881/0882/0883_00_00 == 0984_00_00 (the paradox record): sha256-identical, nothing to add.
  apply SRC DST         tables layer SRC -> DST (Mosslax in Timeless Woods, Decorator on every Smeargle entry)
  check LAYER           realised probability per rule (per spawner and per time/weather condition)
  az SRC DST [FACTOR]   Area Zero projection (VT8 uv-az-spawns-02-compass shape) -> DST with 881-883 added
  azcheck [PROJ]        per-pool shares of 881-883 (no PROJ: VT8_az_spawns.project() in memory, read-only)
  slotspec              D:/Games/Paldea/temp/xt/slot/XT_world-02dc-spec.json (after XT_world-02d)
"""
import json, os, sys
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
XT = Path('D:/Games/Paldea/temp/xt')
PY = sys.executable

PARADOX_WEIGHT_FACTOR = 1.0          # each custom paradox = this x the weight of one existing paradox at the point
MOSSLAX_SHARE = 0.005                # of all Timeless Woods wild spawns
DECORATOR_SHARE = 0.005              # of Smeargle spawns
TIMELESS_WOODS = 'subarea_su01forest'   # SV Kitakami place polygon (r29-dlc-locations.json)
MOSSLAX, DECORATOR, SMEARGLE = (143, 1), (235, 1), 235
CUSTOM_PARADOX = (881, 882, 883)
CUSTOM_ORDINAL = 90000
PARADOX_DEV = tuple(range(978, 994)) + (1017, 1018, 1019, 1020)   # SV dev ids; 1017-1020 via the W12 remap


def scale(share):
    k = 1 / share - 1
    assert abs(k - round(k)) < 1e-9, f'share {share}: 1/share - 1 must be an integer for an exact split'
    return round(k)


def inside(tris, x, z):
    for a, b, c in tris:
        d1 = (x - b[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (z - b[1])
        d2 = (x - c[0]) * (b[1] - c[1]) - (b[0] - c[0]) * (z - c[1])
        d3 = (x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (z - a[1])
        if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
            return True
    return False


def wild(enc_row, spawner):
    """Ordinary wild entry: not a fixed/gift row (BJ), not a boss/event spawner, no fixed moveset."""
    return (not enc_row['id'].startswith('ect_bj_') and enc_row.get('wazaList') is None
            and not any(k in spawner['id'] for k in ('_bj_', 'boss', '_ev_')))


def load(src):
    import W5R_build as w5r
    man = json.loads((PRIV / src / f'{src}.json').read_text())
    paths, trees, schs = {}, {}, {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
                 ('encount', 'encount_data_array.bin')):
        paths[k], = [p for p in man['files'] if p.endswith('/' + n)]
        schs[k], _, _ = w5r.table(k)
        trees[k] = schs[k].decode((PRIV / src / 'romfs' / paths[k]).read_bytes(), enum_names=False)
    return man, paths, trees, schs


def rows(tree):
    return [r for g in tree['values'] for r in g['root']]


def woods_objects(trees):
    poly = json.loads((XT / 'r29-dlc-locations.json').read_text())['kitakami'][TIMELESS_WOODS]
    return {t['Name'] for t in rows(trees['transform'])
            if t['Name'].startswith('spn_k1_') and inside(poly, t['Position']['X'], t['Position']['Z'])}


def in_woods(spawner, objs):
    return any(o['objectName'] in objs for o in spawner.get('appearanceSpawnerObjectInfoList') or [])


def apply(src, dst):
    from W9_flat_write import encode
    out = PRIV / dst
    assert not out.exists(), out
    man, paths, trees, schs = load(src)
    enc = {e['id']: e for e in rows(trees['encount'])}
    objs = woods_objects(trees)
    clones, stats = {}, Counter()

    def clone(eid, form, tag):
        cid = f'{eid}_{tag}'
        if cid not in clones:
            c = deepcopy(enc[eid])
            c.update(id=cid, devNo=form[0], formNo=form[1], wazaList=None)
            assert cid not in enc, cid
            clones[cid] = c
        return cid

    for s in rows(trees['spawner']):
        ents = s.get('encountDataInfoList') or []
        if not ents:
            continue
        woods = in_woods(s, objs)
        new = []
        for e in ents:
            r = enc[e['encountDataId']]
            if woods and wild(r, s):                                   # (b) Mosslax replaces 0.5 % of everything here
                k = scale(MOSSLAX_SHARE)
                new += [dict(e, weight=e['weight'] * k), dict(deepcopy(e), encountDataId=clone(r['id'], MOSSLAX, 'mlx'))]
                stats['mosslax_entries'] += 1
                if r['devNo'] == SMEARGLE and r['formNo'] == 0:
                    stats['woods_smeargle_overlap'] += 1                 # none expected (Smeargle is Blueberry-only)
            elif r['devNo'] == SMEARGLE and r['formNo'] == 0 and wild(r, s):   # (c) Decorator
                k = scale(DECORATOR_SHARE)
                new += [dict(e, weight=e['weight'] * k), dict(deepcopy(e), encountDataId=clone(r['id'], DECORATOR, 'dec'))]
                stats['decorator_entries'] += 1
            else:
                new.append(e)
        if len(new) != len(ents):
            assert all(x['weight'] < 2 ** 31 for x in new), s['id']
            s['encountDataInfoList'] = new
            stats['spawners_changed'] += 1
            stats['woods_spawners'] += woods
    trees['encount']['values'][-1]['root'].extend(clones.values())
    stats.update(woods_objects=len(objs), encount_clones=len(clones))
    bodies = {}
    for k in trees:
        bodies[paths[k]] = encode(schs[k], trees[k])
        assert schs[k].decode(bodies[paths[k]], enum_names=False) == trees[k], k
    files = {}
    for rel, row in man['files'].items():
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        if rel in bodies:
            t.write_bytes(bodies[rel])
            files[rel] = {'sha256': sha256(bodies[rel]).hexdigest(), 'bytes': len(bodies[rel])}
        else:
            os.link(PRIV / src / 'romfs' / rel, t)
            files[rel] = row
    note = {'rules': {'mosslax_share': MOSSLAX_SHARE, 'decorator_share': DECORATOR_SHARE, 'woods': TIMELESS_WOODS},
            **stats}
    (out / f'{dst}.json').write_text(json.dumps({**{k: v for k, v in man.items() if k != 'files'},
        'src': 'XT_custom_spawns.py apply', 'from_layer': src, 'custom_spawns': note,
        'note': f'{src} + W18 custom spawns (Mosslax Timeless Woods 0.5 %, Decorator Smeargle 0.5 %)', 'files': files}, indent=0))
    print(dst, json.dumps(note))
    return note


def check(layer):
    """Per spawner and per (time, weather) condition: custom weight / all active weight (Mosslax) or / Smeargle
    weight (Decorator). Prints the realised min/max and the worst error against the owner's 0.5 %."""
    _, _, trees, _ = load(layer)
    enc = {e['id']: e for e in rows(trees['encount'])}
    objs = woods_objects(trees)
    conds = [(t, w) for t in (0, 1, 2) for w in (0, 1, 2)]
    res = {}
    for rule, target in (('mosslax', MOSSLAX_SHARE), ('decorator', DECORATOR_SHARE)):
        vals, n_sp, tot_c, tot_all = [], 0, 0, 0
        for s in rows(trees['spawner']):
            ents = s.get('encountDataInfoList') or []
            if rule == 'mosslax' and not in_woods(s, objs):
                continue
            kinds = [(e, enc[e['encountDataId']]) for e in ents]
            if rule == 'mosslax':
                pool = [(e, r) for e, r in kinds if wild(r, s) or (r['devNo'], r['formNo']) == MOSSLAX]
                hit = lambda r: (r['devNo'], r['formNo']) == MOSSLAX
            else:
                pool = [(e, r) for e, r in kinds if r['devNo'] == SMEARGLE]
                hit = lambda r: r['formNo'] == 1
            if not any(hit(r) for _, r in pool):
                continue
            n_sp += 1
            for t, w in conds:
                act = [(e, r) for e, r in pool if e['appearedTimeCondition'] in (0, t) and e['appearedWeatherCondition'] in (0, w)]
                a = sum(e['weight'] for e, _ in act)
                c = sum(e['weight'] for e, r in act if hit(r))
                if a:
                    vals.append(c / a)
            tot_c += sum(e['weight'] for e, r in pool if hit(r))
            tot_all += sum(e['weight'] for e, _ in pool)
        res[rule] = {'target': target, 'spawners': n_sp, 'conditions_checked': len(vals),
                     'min': min(vals) if vals else None, 'max': max(vals) if vals else None,
                     'worst_abs_error': max(abs(v - target) for v in vals) if vals else None,
                     'weight_share_overall': tot_c / tot_all if tot_all else None}
    custom = Counter((r['devNo'], r['formNo']) for r in enc.values() if (r['devNo'], r['formNo']) in (MOSSLAX, DECORATOR))
    res['encount_rows'] = {f'{d}-{f}': n for (d, f), n in custom.items()}
    print(json.dumps({'layer': layer, **res}))
    return res


# ------------------------------------------------------------------------------------------------ Area Zero (a)

def paradox_slots():
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    return {int(remap.get(str(d), d)) for d in PARADOX_DEV}


def az_pools(pools, factor=None):
    """pools: [[(ordinal, slot, form, lmin, lmax, sex, weight, masks, flagName)...]] -> same + 881-883 rows."""
    pdx = paradox_slots()
    out, notes = [], []
    for i, pool in enumerate(pools):
        pool = [list(r) for r in pool]
        par = [r for r in pool if r[1] in pdx]
        if not par:
            out.append(pool)
            notes.append(None)
            continue
        open_ = [r for r in par if not r[8]]
        ref = Counter(tuple(r[3:5]) + (r[6], r[7], r[8]) for r in (open_ or par)).most_common(1)[0][0]
        lmin, lmax, w, masks, flag = ref
        w = (PARADOX_WEIGHT_FACTOR if factor is None else factor) * w
        w = int(w) if float(w).is_integer() else w
        assert not any(r[1] in CUSTOM_PARADOX for r in pool), f'pool {i} already has custom paradoxes'
        # synthetic ordinal 90000+slot (no SV roster row; native encounter ids ect_<code>_<ordinal>_<lv> stay unique)
        pool += [[CUSTOM_ORDINAL + s, s, 0, lmin, lmax, 0, w, masks, flag] for s in CUSTOM_PARADOX]
        out.append(pool)
        notes.append({'ref_weight': ref[2], 'custom_weight': w, 'levels': [lmin, lmax], 'flag': flag,
                      'paradoxes': sorted({r[1] for r in par})})
    return out, notes


def az_report(proj, pools, notes):
    pts = Counter(p[5] for p in proj['points'])
    loc = defaultdict(Counter)
    for p in proj['points']:
        loc[p[5]][p[6] if len(p) > 6 else '-'] += 1
    rep = []
    for i, n in enumerate(notes):
        if not n:
            continue
        base = sum(r[6] for r in pools[i] if not r[8])
        full = sum(r[6] for r in pools[i])
        each_open = n['custom_weight'] / base if not n['flag'] and base else 0.0
        rep.append({'pool': i, 'points': pts[i], 'locations': dict(loc[i]), **n,
                    'share_each_story': round(each_open, 4), 'share_each_all_flags': round(n['custom_weight'] / full, 4),
                    'share_3_all_flags': round(3 * n['custom_weight'] / full, 4)})
    return rep


def az(src, dst, factor=None):
    factor = PARADOX_WEIGHT_FACTOR if factor is None else float(factor)
    src, dst = Path(src), Path(dst)
    assert not dst.exists(), dst
    proj = json.loads((src / 'projection.json').read_text())
    pools, notes = az_pools(proj['pools'], factor)
    new = dict(proj, pools=pools)
    dst.mkdir(parents=True)
    body = json.dumps(new).encode()
    (dst / 'projection.json').write_bytes(body)
    man = json.loads((src / 'manifest.json').read_text()) if (src / 'manifest.json').exists() else {}
    rep = az_report(proj, pools, notes)
    man.update(src='XT_custom_spawns.py az', from_projection=str(src), paradox_weight_factor=factor,
               custom_paradox=list(CUSTOM_PARADOX), custom_pools=rep,
               files={'projection.json': {'sha256': sha256(body).hexdigest(), 'size': len(body)}})
    (dst / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(json.dumps(rep))


def azcheck(src=None):
    if src:
        proj = json.loads((Path(src) / 'projection.json').read_text())
    else:
        import VT8_az_spawns as V8
        proj = json.loads(V8.project()[0])
    pools, notes = az_pools(proj['pools'])
    rep = az_report(proj, pools, notes)
    pdx_pts = sum(r['points'] for r in rep)
    for r in rep:
        print(json.dumps({k: r[k] for k in ('pool', 'points', 'locations', 'ref_weight', 'custom_weight', 'flag',
                                            'share_each_story', 'share_each_all_flags')}))
    print(json.dumps({'paradox_pools': len(rep), 'points_with_customs': pdx_pts, 'points_total': len(proj['points'])}))
    (XT / 'r36-az-custom-shares.json').write_text(json.dumps(rep, indent=1))
    return rep


def slotspec():
    p = XT / 'slot/XT_world-02dc-spec.json'
    assert not p.exists(), p
    p.write_text(json.dumps({'label': 'xt-world-02dc',
        'purpose': 'XT round 36 (static, no game launch; run after xt-world-02d): owner custom spawns on xt-world-02d -> '
                   'xt-world-02dc: Mosslax 143-1 replaces 0.5 % of every Timeless Woods wild entry, Decorator Smeargle '
                   '235-1 replaces 0.5 % of every Smeargle entry (shadow entries, exact 1/200 per point/time/weather); '
                   'then the realised-probability check and the round-34 gates. New folders only.',
        'cwd': HERE.as_posix(), 'timeout_seconds': 1800,
        'command': [PY.replace('\\', '/'), '-B', 'XT_custom_spawns.py', 'chain'],
        'env': {'PYTHONIOENCODING': 'utf-8', 'HOLD_SPECIES': '132'}}, indent=1))
    print(p)


def chain():
    import XT_wild06 as W6
    apply('xt-world-02d', 'xt-world-02dc')
    r = check('xt-world-02dc')
    ok = all(r[k]['worst_abs_error'] is not None and r[k]['worst_abs_error'] < 1e-12 for k in ('mosslax', 'decorator'))
    ok &= W6.gates('xt-world-02dc', PRIV / 'w13/fixed-gifts-02-allver')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    a = sys.argv[1:]
    {'apply': lambda: apply(a[1], a[2]), 'check': lambda: check(a[1]), 'az': lambda: az(a[1], a[2], *a[3:4]),
     'azcheck': lambda: azcheck(*a[1:2]), 'slotspec': slotspec, 'chain': chain}[a[0]]()
