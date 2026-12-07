"""VT4: Compass trainer teams with W12 species restored (supersedes vt3-w6t-compass-01's stock-only parties).

The -r2 (TF20) W6T build keeps only members with a stock Z-A pack (W6L 'drop_w12'; an all-W12 party gets the
template lead at the lead's level). The W12 port now serves SV species (mounted pin w12-sv-pokemon@e83ebd8ddf,
personal == sealed w12-sv-pokemon-03-c), so: per trainer (matched by sv_id) take the UNSTRIPPED party from the
pre-TF20 stage, keep each member the pin serves, put it on the r2 row (tf22 trid/header), then run W6T's own
Fix 18 shape + Fix 19 legalize with drop_w12=False and the pin's personal (learnsets), exactly as W6T does.
Served = stock Z-A pack, or (pin personal row present AND (dev, form) has a model in the pin's catalogue).

  python VT4_w6t_compass.py --dry      counts (W6T + DK league), Area One teams, unservable list (read-only)
  python VT4_w6t_compass.py --build    private/vt4-w6t-compass-02/vxpatch + temp/vt/VX_candidates-vt4.json (copy)
"""
import copy
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VT3_w6t_compass as V3  # noqa: E402
import W6L_party_legal as L  # noqa: E402

P = V3.PRIVATE
PIN = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')
NAME = 'vt4-w6t-compass-02'
OUT = P / NAME / 'vxpatch'
REG = Path('D:/Games/Paldea/temp/vt/VX_candidates-vt4.json')
PAIRS = [('compass', 'w6t-c-ds01-t1', 'w6t-c-ds01-t1-r2-tf22', 'w6t-paldea-trainers-compass'),
         ('stock', 'w6t-ds01-t1-tf7', 'w6t-ds01-t1-r2-tf22', 'w6t-paldea-trainers')]
LEAGUE = P / 'chatgpt/DK/release/w6t-league-02-tf7/compass/romfs' / V3.REL


def served_fn():
    import W12Q_coverage as Q
    import W20_moves03 as M
    pers = M.za_personal((PIN / 'avalon/data/personal_array.bin').read_bytes())
    cat = set().union(*Q.folder_forms(PIN).values())

    def served(dev, form):
        if L.has_stock_pack(dev, form):
            return True, 'stock'
        r = pers.get((dev, form))
        if not (r and r['present']):
            return False, 'not present in pin personal'
        if (dev, form) not in cat:
            return False, 'no model in pin catalogue'
        return True, 'w12 pin'
    return served, pers


def stage(name, mod):
    body = (P / name / 'overlay/mods' / mod / 'romfs' / V3.REL).read_bytes()
    man = json.loads((P / name / 'overlay/overlay-manifest.json').read_text(encoding='utf-8'))
    return body, {t['sv_id']: t['trid'] for t in man['trainers']}


def party(row):
    return [row[f'poke{i}'] for i in range(1, 7) if row[f'poke{i}']['devId'] not in ('DEV_NULL', 0)]


def plan():
    import W6S_trainer_shape as S
    from W9_flat_write import encode
    schema = L._schema()
    dev_ids, _ = L._enums(schema)
    num = lambda d: dev_ids.get(d, d) if isinstance(d, str) else d
    served, _ = served_fn()
    pin_personal = (PIN / 'avalon/data/personal_array.bin').read_bytes()
    learn = S.learnsets(pin_personal)
    waza_names = dict(L._enums(schema)[1])
    stats, unserv, area1, rows = Counter(), Counter(), {}, {}
    done = set()
    for kind, base_name, r2_name, mod in PAIRS:
        bbody, bids = stage(base_name, mod)
        rbody, rids = stage(r2_name, mod)
        base = {r['trid']: r for r in schema.decode(bbody)['values']}
        value = schema.decode(rbody)
        byid = {r['trid']: r for r in value['values']}
        trids = []
        for sv_id, rt in rids.items():
            if sv_id in done or sv_id not in bids:
                continue
            done.add(sv_id)
            full, r2 = party(base[bids[sv_id]]), byid[rt]
            had = party(r2)
            keep = []
            for p in full:
                ok, why = served(num(p['devId']), p['formId'])
                if ok and not L.has_stock_pack(num(p['devId']), p['formId']):
                    ls = learn.get((num(p['devId']), p['formId'])) or learn.get((num(p['devId']), 0)) or []
                    if not S.level_moves(ls, p['level'], waza_names):
                        ok, why = False, 'no Z-A move in its pin learnset at its level (Fix 16/19 refuse)'
                (keep.append(p) if ok else unserv.update([(p['devId'], p['formId'], why)]))
            stock_kept = sum(L.has_stock_pack(num(p['devId']), p['formId']) for p in full)
            stats[f'{kind}_members'] += len(full)
            stats[f'{kind}_dropped_by_stock_rule'] += len(full) - stock_kept
            stats[f'{kind}_template_substituted'] += int(stock_kept == 0)
            stats[f'{kind}_restored_now'] += len(keep) - stock_kept
            stats[f'{kind}_still_unservable'] += len(full) - len(keep)
            if keep:
                empty = next((copy.deepcopy(r2[f'poke{i}']) for i in range(6, 0, -1)
                              if r2[f'poke{i}']['devId'] in ('DEV_NULL', 0)), None) or \
                    copy.deepcopy(next(r for r in value['values'] if r['trid'] == S.TEMPLATE)['poke6'])
                slots = [copy.deepcopy(p) for p in keep] + [empty] * (6 - len(keep))
                r2.update({f'poke{i}': p for i, p in enumerate(slots, 1)})
            trids.append(rt)
            if sv_id.startswith('area01_'):
                area1[sv_id] = (' '.join(f"{p['devId']}:{p['level']}" for p in had),
                                ' '.join(f"{p['devId']}:{p['level']}" for p in keep))
        out = encode(schema, value)
        out, _ = S.shape_rows(out, trids, slot='fix18', personal=pin_personal)
        out, _ = L.legalize_rows(out, trids, personal=pin_personal, drop_w12=False)
        vxrows = V3.rows(out)                       # VX codec form, the same row shape vt3's patch upserts
        rows.update({t: vxrows[t] for t in trids})
    return stats, unserv, area1, rows, schema


def league(served, schema):
    import W6S_trainer_shape as S
    dev_ids, _ = L._enums(schema)
    stock = {r['trid'] for r in S._stock_rows(schema)}
    c, bad = Counter(), Counter()
    for r in schema.decode(LEAGUE.read_bytes())['values']:
        if r['trid'] in stock:
            continue
        for p in party(r):
            d = dev_ids.get(p['devId'], p['devId']) if isinstance(p['devId'], str) else p['devId']
            ok, why = served(d, p['formId'])
            c['members'] += 1
            c['stock_pack'] += L.has_stock_pack(d, p['formId'])
            if not ok:
                bad[(p['devId'], p['formId'], why)] += 1
    return c, bad


def main():
    stats, unserv, area1, rows, schema = plan()
    print('W6T (250 trainers):', dict(stats))
    served, _ = served_fn()
    c, bad = league(served, schema)
    print(f"DK league (tf7, no stock-only strip): members {c['members']}, stock-pack {c['stock_pack']}, "
          f"W12-served {c['members'] - c['stock_pack'] - sum(bad.values())}, unservable {sum(bad.values())}")
    for (d, f, why), n in (unserv + bad).most_common(12):
        print(f'  unservable {d} form {f} x{n}: {why}')
    for k, (a, b) in area1.items():
        print(f'  {k}: r2 [{a}] -> vt4 [{b}]')
    if '--build' in sys.argv:
        import VX_candidates as vx
        target = OUT / (V3.REL + '.json')
        if target.exists():
            raise SystemExit(f'{target} exists; new label instead')
        mounted = set(stage('w6t-ds01-t1-r2-tf22', 'w6t-paldea-trainers')[1].values())   # placements the build mounts
        extra = sorted(set(rows) - mounted)
        rows = {k: v for k, v in rows.items() if k in mounted}
        print('Compass-only trainers left out (no stock placement):', extra)
        assert len(rows) == 250 and all(k.startswith(V3.W6T) for k in rows), len(rows)
        target.parent.mkdir(parents=True)
        # VX codec form (ints) so it upserts like vt3: re-read through the VX codec of the encoded rows
        target.write_text(json.dumps({'upsert': list(rows.values()), 'delete': []}, default=str), encoding='utf-8')
        reg = json.loads(vx.LIST.read_bytes())
        reg['layers'][NAME] = {'roots': [], 'patches': f'{NAME}/vxpatch'}
        reg['rules'][NAME] = {'before': ['vx-proven-merge-02']}
        REG.write_text(json.dumps(reg, indent=1), encoding='utf-8')
        (P / NAME / 'manifest.json').write_text(json.dumps({'kind': 'vt4-w6t-compass', 'pin': str(PIN),
                                                            'stats': stats, 'base': 'proven:current'}, indent=1))
        print(target)


if __name__ == '__main__':
    main()
