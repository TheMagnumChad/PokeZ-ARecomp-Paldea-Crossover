"""XT round 7: xt-wild-poco-02 = xt-wild-poco-01 with Violet's grouping in Z-A's native spawner fields. Static.

Violet: each roster row carries bandrate (chance %), bandtype (1 = same-species group, 2 = leader + bandpoke
companion, e.g. Pawmo + Pawmi), bandpoke / bandSex / bandFormno. No group SIZE exists in Violet's data (roster,
encount settings, object_generation_range: EncountPokemon max 15 alive, ring 25-40 m, despawn 45 m), so sizes are
AUTHORED below. Z-A: appearanceInfo {minCount, maxCount} per spawner object (AO/W5D write 1/1 everywhere).

Method (no scene edits; leaf scenes name objects, not spawner ids): an added AO spawner whose pool holds band rows is
split over its own points. Each band row gets round(points x its weight share) points (>= 1 if the share is >= 1/32)
in a new spawner row with only that row and the authored group count; type 2 also gets a companion spawner on the
next points (bandpoke species at bandFormno/bandSex, the leader's levels, count 1-2, the leader's time condition).
The remaining points keep the non-band pool as singles. Spawner ids follow AO's id_<first objectName>.
AUTHORED sizes: type 1 min 2 if bandrate >= 70 else 1, max 3 (2 if bandrate < 40); type 2 leader 1, companions 1-2.
Why: SV groups read as 2-3 animals (inferred, not measured); the cap keeps a spawner well under Violet's 15 alive.
Usage: XT_wild_groups.py build | --check
"""
import json
import os
import re
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AO_build_spawns as AO  # noqa: E402
import W5R_build as w5r  # noqa: E402
from W9_flat_write import encode  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = PRIV / 'xt-wild-poco-01'
OUT = PRIV / 'xt-wild-poco-02'


def counts(row):
    rate = row['bandrate']
    return {'minCount': 2 if rate >= 70 else 1, 'maxCount': 3 if rate >= 40 else 2}


def present(slot, form, national):
    cat = json.loads((PRIV / 'w12/za-catalog-walk.json').read_text())
    za = {(r['f0'].get('f0', 0), r['f0'].get('f1', 0)) for r in cat['f1'] if r.get('f1')}
    info = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species'].get(str(national), {}).get('w12') or {}
    folder = info.get('model_folder') or ''
    w12 = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
    return (slot, form) in za or (bool(info.get('ported')) and form == 0 and (w12 / folder[:6] / folder).is_dir())


def roster():
    from sv_source import selected
    from W5D_build_spawns import source_game
    donor = selected(expected='violet', fixture=True)       # stock Violet: the merge's AO input
    with source_game(donor, None) as g:
        d, _ = AO.regions(g, ('paldea',))
    return d['paldea'][1]


def build(write=True):
    ro = roster()
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    files = json.loads((SRC / 'xt-wild-poco-01.json').read_text())['files']
    paths = {k: [p for p in files if p.endswith('/' + n)][0] for k, n in
             (('spawner', 'pokemon_spawner_data_array.bin'), ('encount', 'encount_data_array.bin'))}
    trees, schemas = {}, {}
    for k, p in paths.items():
        schemas[k], _, _ = w5r.table(k)
        trees[k] = schemas[k].decode((SRC / 'romfs' / p).read_bytes(), enum_names=False)
    enc_groups = [g['root'] for g in trees['encount']['values']] if set(trees['encount']) == {'values'} \
        and set(trees['encount']['values'][0]) == {'root'} else [next(iter(trees['encount'].values()))]
    enc_by_id = {r['id']: r for g in enc_groups for r in g}
    spn_groups = [g['root'] for g in trees['spawner']['values']] if set(trees['spawner']) == {'values'} \
        and set(trees['spawner']['values'][0]) == {'root'} else [next(iter(trees['spawner'].values()))]
    stats = {'split_spawners': 0, 'group_spawners': 0, 'companion_spawners': 0, 'new_encounters': 0}
    for group in spn_groups:
        out_rows = []
        for s in group:
            if not re.fullmatch(r'id_spn_bd_\d{14}', s['id']):
                out_rows.append(s)
                continue
            entries = s['encountDataInfoList'] or []
            band = [e for e in entries if (m := re.fullmatch(r'ect_bd_(\d+)_\d+_\d+', e['encountDataId']))
                    and ro[int(m[1])]['bandrate']]
            objs = s['appearanceSpawnerObjectInfoList']
            total = sum(e['weight'] for e in entries)
            if not band or len(objs) < 2 or not total:
                out_rows.append(s)
                continue
            rest_objs, new_rows = list(objs), []
            for e in band:
                row = ro[int(e['encountDataId'].split('_')[2])]
                n = round(len(objs) * e['weight'] / total)
                if row['bandtype'] == 2:
                    cslot0 = remap.get(str(row['bandpoke']), row['bandpoke'])
                    # no model for the companion (e.g. Paldean Wooper 194/1): leave the leader as a single
                    n = max(n, 2) if len(rest_objs) >= 3 and present(cslot0, row['bandFormno'], row['bandpoke']) else 0
                if not n or len(rest_objs) - n < 1:
                    continue
                take, rest_objs = rest_objs[:n], rest_objs[n:]
                if row['bandtype'] == 2:
                    lead, comp = take[:max(1, n // 2)], take[max(1, n // 2):]
                    cslot = remap.get(str(row['bandpoke']), row['bandpoke'])
                    lo, hi = enc_by_id[e['encountDataId']]['minLevel'], enc_by_id[e['encountDataId']]['maxLevel']
                    cid = f'ect_bc_{row["bandpoke"]:04}_{row["bandFormno"]:02}_{lo:02}_{hi:02}'
                    if cid not in enc_by_id:
                        c = deepcopy(enc_by_id[e['encountDataId']])
                        c.update(id=cid, devNo=cslot, formNo=row['bandFormno'],
                                 sex=-1 if row['bandSex'] == 0 else row['bandSex'] - 1)
                        enc_groups[0].append(c)
                        enc_by_id[cid] = c
                        stats['new_encounters'] += 1
                    parts = ((lead, e, {'minCount': 1, 'maxCount': 1}),
                             (comp, dict(e, encountDataId=cid), {'minCount': 1, 'maxCount': 2}))
                    stats['companion_spawners'] += 1
                else:
                    parts = ((take, e, counts(row)),)
                for pts, entry, ai in parts:
                    ns = deepcopy(s)
                    ns['id'] = f'id_{pts[0]["objectName"]}'
                    ns['appearanceSpawnerObjectInfoList'] = [dict(o, appearanceInfo=ai) for o in pts]
                    ns['encountDataInfoList'] = [dict(entry, maxCount=len(pts) * ai['maxCount'])]
                    new_rows.append(ns)
                    stats['group_spawners'] += 1
            if not new_rows:
                out_rows.append(s)
                continue
            base = deepcopy(s)
            base['appearanceSpawnerObjectInfoList'] = rest_objs
            base['id'] = f'id_{rest_objs[0]["objectName"]}'
            kept = [x for x in entries if x not in band] or entries
            base['encountDataInfoList'] = [dict(x, maxCount=len(rest_objs)) for x in kept]
            out_rows += [base] + new_rows
            stats['split_spawners'] += 1
        # every object still belongs to exactly one spawner; ids unique
        before = sorted(o['objectName'] for r in group for o in r['appearanceSpawnerObjectInfoList'] or [])
        after = sorted(o['objectName'] for r in out_rows for o in r['appearanceSpawnerObjectInfoList'] or [])
        assert before == after, 'object set changed'
        assert len({r['id'] for r in out_rows}) == len(out_rows), 'duplicate spawner id'
        group[:] = out_rows
    bodies = {}
    for k in ('spawner', 'encount'):
        bodies[k] = encode(schemas[k], trees[k])
        assert schemas[k].decode(bodies[k], enum_names=False) == trees[k], f'{k} round trip'
    print(json.dumps(stats), {k: len(v) for k, v in bodies.items()})
    if not write:
        return
    assert not OUT.exists(), f'{OUT} exists'
    rows = {}
    for logical, meta in files.items():
        t = OUT / 'romfs' / logical
        t.parent.mkdir(parents=True, exist_ok=True)
        key = next((k for k, p in paths.items() if p == logical), None)
        if key:
            t.write_bytes(bodies[key])
            rows[logical] = {'sha256': sha256(bodies[key]).hexdigest(), 'bytes': len(bodies[key])}
        else:
            os.link(SRC / 'romfs' / logical, t)
            rows[logical] = meta
    (OUT / 'xt-wild-poco-02.json').write_text(json.dumps({'src': 'XT_wild_groups.py', 'files': rows, 'stats': stats,
        'switches_needed': {'LARECOMP_W5R_ZONE_LOTTERY': '1'},
        'note': 'xt-wild-poco-01 + Violet band groups (authored sizes). Use instead of -01, never both.'}, indent=0))
    print(OUT / 'xt-wild-poco-02.json')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--check']:
        build(write=False)
    elif a == ['build']:
        build()
    else:
        raise SystemExit(__doc__)
