"""XT round 31: SV fixed encounters (BJ/W13 fixed-gifts-01, Compass) against a wild layer, by species, place and level.
Source: private/w13/fixed-gifts-01/compass-projection.json ('fixed': SV fixed_symbol placements, each with a BJ status)
and compass-merge-rows.json (the 393 'spawner_candidate' rows HX merges into wrlv-*, ids spn_bj_/ect_bj_ in order).
For each merge row: the layer must hold encount ect_bj_N with the same devNo/formNo/level and transform spn_bj_N at
the same position (0.01 m). Also prints every fixed entry's class and whether XT's layers carry it.
Usage: XT_fixed_check.py LAYER [OUT_JSON]   LAYER as XT_version_check (W5D/HX overlay-manifest folder or XT layer)
"""
import json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_version_check as V  # noqa: E402

BJ = V.PRIV / 'w13/fixed-gifts-01'
CLASS = {'spawner_candidate': 'merged: plain fixed symbol (XT wild layers carry it through the HX merge)',
         'tera_binding_required': 'wandering/fixed Tera Pokemon: needs a Tera binding, NOT merged',
         'group_binding_required': 'fixed group (several bound symbols), NOT merged',
         'watch_behavior_required': 'fixed symbol with a watch/sleep behaviour, NOT merged',
         'placement_unresolved': 'placement not resolved to a world point, NOT merged',
         'other_scene': 'placed in another scene (DLC/Area Zero/interior), NOT merged into p1_wrlv',
         'w12_slot_unresolved': 'species has no W12 slot, NOT merged'}


def tables(layer):
    import W5R_build as w5r
    fs = V.files_of(layer)
    t = {}
    for k, n in V.TABLES:
        p, = [v for rel, v in fs.items() if rel.endswith('/' + n)]
        sch, _, _ = w5r.table(k)
        t[k] = [r for g in sch.decode(p.read_bytes(), enum_names=False)['values'] for r in g['root']]
    return t


def main(layer, out=None):
    proj = json.loads((BJ / 'compass-projection.json').read_text(encoding='utf-8'))
    rows = json.loads((BJ / 'compass-merge-rows.json').read_text(encoding='utf-8'))
    t = tables(layer)
    enc = {e['id']: e for e in t['encount']}
    pos = {r['Name']: r['Position'] for r in t['transform']}
    res = Counter()
    bad = []
    by_species = defaultdict(list)
    for e, tr in zip(rows['encount'], rows['transform']):
        got, p = enc.get(e['id']), pos.get(tr['Name'])
        ok_e = got is not None and all(got[k] == e[k] for k in ('devNo', 'formNo', 'minLevel', 'maxLevel'))
        ok_p = p is not None and math.dist([p[a] for a in 'XYZ'], [tr['Position'][a] for a in 'XYZ']) <= 0.01
        res['ok' if ok_e and ok_p else 'missing' if got is None else 'differs'] += 1
        if not (ok_e and ok_p):
            bad.append({'id': e['id'], 'dev': e['devNo'], 'level': e['minLevel'], 'encount': bool(got), 'position_ok': ok_p})
        by_species[(e['devNo'], e['formNo'])].append((e['minLevel'], [round(tr['Position'][a]) for a in 'XZ'], ok_e and ok_p))
    classes = Counter(r['status'] for r in proj['fixed'])
    notmerged = defaultdict(list)
    for r in proj['fixed']:
        if r['status'] != 'spawner_candidate':
            sp = r['source_parameters']
            notmerged[r['status']].append(f"{sp['devId']}-{sp['formId']} L{sp.get('level')} {r['key']}")
    gated = json.loads((BJ / 'compass-gated-encounters.json').read_text(encoding='utf-8'))
    report = {'layer': layer, 'merge_rows': len(rows['encount']), 'result': dict(res), 'bad': bad[:50],
              'species': {f'{d}-{f}': v for (d, f), v in sorted(by_species.items())},
              'classes': {k: [n, CLASS.get(k, '?')] for k, n in classes.items()},
              'not_merged': {k: v for k, v in notmerged.items()},
              'gated_not_in_wild_layers': [(g['source_key'], g['encount']['devNo'], g['encount']['minLevel'],
                                            g.get('runtime_enabled')) for g in gated],
              'roaming_coins': len(proj['coins'])}
    print(json.dumps({'layer': layer, 'merge_rows': report['merge_rows'], 'result': report['result'],
                      'species': len(by_species), 'classes': dict(classes), 'gated': len(gated), 'coins': len(proj['coins'])}))
    if out:
        Path(out).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
    return report


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--gate']
    rep = main(args[0], args[1] if len(args) > 1 else None)
    if '--gate' in sys.argv and rep['result'].get('ok', 0) != rep['merge_rows']:   # build gate: every merged row exact
        print('FAIL: fixed rows not at SV species/level/position:', [b['id'] for b in rep['bad']][:10])
        sys.exit(1)
