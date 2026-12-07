"""XT round 11: private/xt-wild-paldea-02 = -01 with share-preserving minimal groups (generated from XT_wild_paldea.py).

Violet/Compass have NO group size (EncountPokeData: bandrate/bandtype/bandpoke/bandSex/bandFormno only; no size in Lua
or object_generation_range), so groups are the smallest SV can show: same-species pairs (count 2; 1-2 if bandrate < 50),
leader + one companion. Each group spawner gets round(points x weight share / expected group size) points, so the
expected alive count of every species equals its SV/Compass lottery share (no fill-order bias). Rest as -01:

Source: private/w5/wrlv-03-violet-compass-pw (HX merge of AO's Compass world stage 05de1034.. + W13; 9229 added
spawners, 62516 transforms, 2051 encounters over every p1_wrlv tile). Same steps as the Poco cuts:
  1. roots re-patched on the shared build's p1_wrlv root (XT_wild: W9X_titan.patch_root; wrlv-03 replaces 083eac05..)
  2. Violet band groups (XT_wild_groups rules, authored sizes) with the COMPASS roster (AO Compass ordinals)
  3. alphas off on added encounters (oyabunProbability 0, oyabunAdditionalLevel 0): user decision pending; SV has none
Time of day: AO's per-row hour conditions from Violet's morning/noon/evening/night masks are kept as built.
Usage: XT_wild_paldea.py build | --check
"""
import json
import os
import re
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402
import XT_wild as XW  # noqa: E402
import XT_wild_groups as XG  # noqa: E402
from W9_flat_write import encode  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
MERGED = PRIV / 'w5/wrlv-03-violet-compass-pw'
OUT = PRIV / 'xt-wild-paldea-02'
TABLES = {'spawner': 'pokemon_spawner_data_array.bin', 'encount': 'encount_data_array.bin'}


def compass_roster():
    import AO_build_spawns as AO
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    donor = selected(expected='violet', fixture=True)
    with source_game(donor, compass_layer(donor, donor.edition, 'compass')) as g:
        d, _ = AO.regions(g, ('paldea',))
    return d['paldea'][1]


def groups_of(tree):
    return [g['root'] for g in tree['values']] if set(tree) == {'values'} and tree['values'] and \
        set(tree['values'][0]) == {'root'} else [next(iter(tree.values()))]


def apply_groups(spn_tree, enc_tree, ro, remap):
    """XT_wild_groups.build's split, as a function over decoded trees (same authored sizes)."""
    enc_groups = groups_of(enc_tree)
    enc_by_id = {r['id']: r for g in enc_groups for r in g}
    stats = {'split_spawners': 0, 'group_spawners': 0, 'companion_spawners': 0, 'new_encounters': 0}
    for group in groups_of(spn_tree):
        out_rows = []
        for s in group:
            entries = s['encountDataInfoList'] or []
            if not re.fullmatch(r'id_spn_bd_\d{14}', s['id']):
                out_rows.append(s)
                continue
            band = [e for e in entries if (m := re.fullmatch(r'ect_bd_(\d+)_\d+_\d+', e['encountDataId']))
                    and ro[int(m[1])]['bandrate']]
            objs, total = s['appearanceSpawnerObjectInfoList'], sum(e['weight'] for e in entries)
            if not band or len(objs) < 2 or not total:
                out_rows.append(s)
                continue
            rest, new_rows = list(objs), []
            for e in band:
                row = ro[int(e['encountDataId'].split('_')[2])]
                size = 2.0 if row['bandrate'] >= 50 or row['bandtype'] == 2 else 1.5
                n = round(len(objs) * e['weight'] / total / size)
                if row['bandtype'] == 2:
                    cslot = remap.get(str(row['bandpoke']), row['bandpoke'])
                    n = 2 * n if n and len(rest) >= 3 and XG.present(cslot, row['bandFormno'], row['bandpoke']) else 0
                if not n or len(rest) - n < 1:
                    continue
                take, rest = rest[:n], rest[n:]
                if row['bandtype'] == 2:
                    lead, comp = take[:max(1, n // 2)], take[max(1, n // 2):]
                    src = enc_by_id[e['encountDataId']]
                    cid = f'ect_bc_{row["bandpoke"]:04}_{row["bandFormno"]:02}_{src["minLevel"]:02}_{src["maxLevel"]:02}'
                    if cid not in enc_by_id:
                        c = deepcopy(src)
                        c.update(id=cid, devNo=cslot, formNo=row['bandFormno'],
                                 sex=-1 if row['bandSex'] == 0 else row['bandSex'] - 1)
                        enc_groups[0].append(c)
                        enc_by_id[cid] = c
                        stats['new_encounters'] += 1
                    parts = ((lead, e, {'minCount': 1, 'maxCount': 1}),
                             (comp, dict(e, encountDataId=cid), {'minCount': 1, 'maxCount': 1}))
                    stats['companion_spawners'] += 1
                else:
                    parts = ((take, e, {'minCount': 2 if row['bandrate'] >= 50 else 1, 'maxCount': 2}),)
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
            base['appearanceSpawnerObjectInfoList'] = rest
            base['id'] = f'id_{rest[0]["objectName"]}'
            base['encountDataInfoList'] = [dict(x, maxCount=len(rest)) for x in ([x for x in entries if x not in band]
                                                                                  or entries)]
            out_rows += [base] + new_rows
            stats['split_spawners'] += 1
        before = sorted(o['objectName'] for r in group for o in r['appearanceSpawnerObjectInfoList'] or [])
        after = sorted(o['objectName'] for r in out_rows for o in r['appearanceSpawnerObjectInfoList'] or [])
        assert before == after and len({r['id'] for r in out_rows}) == len(out_rows), 'split readback'
        group[:] = out_rows
    return stats


def build(write=True):
    with patch.object(XW, 'MERGED', MERGED):
        files = XW.plan()
    ro = compass_roster()
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    trees, schemas, paths = {}, {}, {}
    for k, name in TABLES.items():
        paths[k], = [p for p in files if p.endswith('/' + name)]
        schemas[k], stock, _ = w5r.table(k)
        kind, src, _, _ = files[paths[k]]
        trees[k] = schemas[k].decode(src.read_bytes() if kind == 'link' else src, enum_names=False)
    stats = apply_groups(trees['spawner'], trees['encount'], ro, remap)
    _, stock, _ = w5r.table('encount')
    stock_ids = {r['id'] for r in w5r.rows_of(stock)}
    alphas = 0
    for g in groups_of(trees['encount']):
        for r in g:
            if r['id'] not in stock_ids and (r.get('oyabunProbability') or r.get('oyabunAdditionalLevel')):
                r['oyabunProbability'], r['oyabunAdditionalLevel'] = 0.0, 0
                alphas += 1
    stats['alphas_removed'] = alphas
    for k in TABLES:
        body = encode(schemas[k], trees[k])
        assert schemas[k].decode(body, enum_names=False) == trees[k], f'{k} round trip'
        files[paths[k]] = ('bytes', body, sha256(body).hexdigest(), len(body))
    print(json.dumps(stats), len(files), 'files')
    if not write:
        return
    assert not OUT.exists(), f'{OUT} exists'
    rows = {}
    for logical, (kind, src, h, n) in files.items():
        t = OUT / 'romfs' / logical
        t.parent.mkdir(parents=True, exist_ok=True)
        if kind == 'link':
            os.link(src, t)
        else:
            t.write_bytes(src)
        rows[logical] = {'sha256': h, 'bytes': n}
    (OUT / 'xt-wild-paldea-02.json').write_text(json.dumps({'src': 'XT_wild_paldea.py', 'files': rows, 'stats': stats,
        'source': str(MERGED), 'switches_needed': {'LARECOMP_W5R_ZONE_LOTTERY': '1'},
        'note': 'All-Paldea SV+Compass wild spawns, share-preserving minimal groups, alphas off. Never stack with other xt-wild layers.'},
        indent=0))
    print(OUT / 'xt-wild-paldea-02.json')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--check']:
        build(write=False)
    elif a == ['build']:
        build()
    else:
        raise SystemExit(__doc__)
