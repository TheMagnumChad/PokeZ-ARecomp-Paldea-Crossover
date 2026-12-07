"""VT6: repaired DK league trdata as a VX patch candidate (static; no generator edited).

  python -B VT6_league.py [--pin DIR]            dry: substitutions + donor-move cases, per pin
  python -B VT6_league.py --build [--pin DIR]    write private/vt6-league-repair-01/vxpatch (+ -donor variant json)

Rule (lead VT6): keep every servable member; an unservable FORM becomes the nearest servable form of the same species
(form 0 first, then the lowest served form) with level moves re-derived (W6L Fix 19 on the mounted pin learnset);
a member whose species has NO learnset move at its level on the pin keeps its slot only through the user-approved
donor rule (W20 converted moves: SV learnset at its level filtered by moves-08 trainer-waza `supported`). Those slots
need moves-08 + the W20 learnset regeneration mounted, so they go to a separate -donor patch; the base patch leaves
them out (party compacted) and lists them.
"""
import copy
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VT3_w6t_compass as V3  # noqa: E402
import VT4_w6t_compass as V4  # noqa: E402
import W6L_party_legal as L  # noqa: E402
import W6S_trainer_shape as S  # noqa: E402

NAME = 'vt6-league-repair-01'
OUT = V3.PRIVATE / NAME
TW = V3.PRIVATE / 'w20/moves-08/trainer-waza-08.json'


def donor_moves(dev, form, level, waza_names):
    import W20_moves03 as M
    from W4_area_import import resolve
    if 'sv' not in donor_moves.__dict__:
        donor_moves.sv = M.sv_personal(resolve([M.PERSONAL], seconds=120, limit=64 << 20)[M.PERSONAL][1])
        tw = json.loads(TW.read_text(encoding='utf-8'))
        donor_moves.names = {**waza_names, **{v: k for k, v in tw['enum_ext'].items()}}
        donor_moves.ok = {m for m in tw['supported'] if m in donor_moves.names}
    ls = (donor_moves.sv.get((dev, form)) or donor_moves.sv.get((dev, 0)) or {}).get('learnset') or []
    return [donor_moves.names[m] for m in S.level_moves(ls, level, donor_moves.ok)]


def plan(pin):
    from W9_flat_write import encode
    V4.PIN = pin
    served, pers = V4.served_fn()
    schema = L._schema()
    dev_ids, waza_names = L._enums(schema)
    learn = S.learnsets((pin / 'avalon/data/personal_array.bin').read_bytes())
    stock = {r['trid'] for r in S._stock_rows(schema)}
    value = schema.decode(V4.LEAGUE.read_bytes())
    subs, donor, c, changed = [], [], Counter(), []

    def moves_ok(dev, form, lv):
        ls = learn.get((dev, form)) or learn.get((dev, 0)) or []
        return L.has_stock_pack(dev, form) or bool(S.level_moves(ls, lv, waza_names))

    for r in value['values']:
        if r['trid'] in stock:
            continue
        keep, touched, empty = [], False, None
        for i in range(1, 7):
            p = r[f'poke{i}']
            if p['devId'] in ('DEV_NULL', 0):
                empty = empty or copy.deepcopy(p)
                continue
            c['members'] += 1
            dev, form = dev_ids.get(p['devId'], p['devId']), p['formId']
            ok, why = served(dev, form)
            if ok and moves_ok(dev, form, p['level']):
                keep.append(p)
                continue
            touched = True
            if ok:     # served model, no move at its level -> donor rule
                dm = donor_moves(dev, form, p['level'], waza_names)
                donor.append(dict(trid=r['trid'], slot=i, dev=p['devId'], form=form, level=p['level'], moves=dm,
                                  why='no pin learnset move at its level', blocked=not dm))
                c['donor'] += 1
                continue
            forms = sorted({f for (d, f) in pers if d == dev} | {0}, key=lambda f: (f != 0, f))
            alt = next((f for f in forms if f != form and served(dev, f)[0] and moves_ok(dev, f, p['level'])), None)
            if alt is None:
                donor.append(dict(trid=r['trid'], slot=i, dev=p['devId'], form=form, level=p['level'], moves=[],
                                  why=f'{why}; no servable form of the species', blocked=True))
                c['dropped'] += 1
                continue
            subs.append(dict(trid=r['trid'], slot=i, dev=p['devId'], level=p['level'], form=form, to_form=alt, why=why))
            p = copy.deepcopy(p)
            p['formId'] = alt
            for w in range(1, 5):                     # Fix 19 below re-derives moves for the new form
                p[f'waza{w}'] = {'wazaId': L.NULL_WAZA, 'isPlusWaza': False}
            keep.append(p)
            c['substituted'] += 1
        if touched and not keep:   # whole party is donor-only (e.g. two Dittos): row left as the league ships it
            c['rows_left_for_donor'] += 1
        elif touched:
            if empty is None:
                empty = copy.deepcopy(next(x for x in value['values'] if x['trid'] == S.TEMPLATE)['poke6'])
            for i in range(1, 7):
                r[f'poke{i}'] = keep[i - 1] if i <= len(keep) else copy.deepcopy(empty)
            changed.append(r['trid'])
    body = encode(schema, value)
    body, rep = L.legalize_rows(body, changed, personal=(pin / 'avalon/data/personal_array.bin').read_bytes(),
                                drop_w12=False)
    return c, subs, donor, changed, body, rep


def main(argv):
    pin = Path(argv[argv.index('--pin') + 1]) if '--pin' in argv else V4.PIN
    c, subs, donor, changed, body, rep = plan(pin)
    print(f'pin {pin}: {dict(c)}; trainers changed {len(changed)}')
    for s in subs:
        print(f"  sub  {s['trid']} slot {s['slot']} {s['dev']} L{s['level']} form {s['form']} -> {s['to_form']} ({s['why']})")
    for d in donor:
        print(f"  donor {d['trid']} slot {d['slot']} {d['dev']}-{d['form']} L{d['level']}: {d['moves'] or 'BLOCKED'} ({d['why']})")
    if '--build' not in argv:
        return
    target = OUT / 'vxpatch' / (V3.REL + '.json')
    if target.exists():
        raise SystemExit(f'{target} exists; new label instead')
    rows = V3.rows(body)
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps({'upsert': [rows[t] for t in changed], 'delete': []}, default=str), encoding='utf-8')
    (OUT / 'substitutions.json').write_text(json.dumps({'pin': str(pin), 'stats': c, 'substitutions': subs,
                                                        'donor_slots': donor, 'fix19': rep}, indent=1, default=str),
                                            encoding='utf-8')
    print(target, len(changed), 'rows')


if __name__ == '__main__':
    main(sys.argv[1:])
