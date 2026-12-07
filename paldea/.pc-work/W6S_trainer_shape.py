"""W6S (Fix 16, Claude T3 child, 2026-12-01): give new TrainerData rows the stock talk-trainer shape.

Shared helper for every generator that appends trainer battles (W6C, W6T, W6H/EW, gyms, DLC/EC, PG, ET/EY, W25...).

Stock census (static, trdata_array.bin vs trainer_btl_data_global.bin): every one of the 259 stock trids that a btl row
references has moneyRate > 0, and every Pokemon in its party has at least one explicit move. The royale/dim rows
(3,173 of the 3,557 moneyRate-0 rows; WAZA_NULL x4, IV 5 / EV 10) are never started by a btl row. The AD rosters
that W6 generators build on have that royale shape.

shape_rows() rebuilds the named rows from a stock TEMPLATE row (default Ev_sub_004_010, Distan, the tr_boy talk
trainer the W6C A/B runs battle with). It keeps only identity and party:
  identity: trid, trtype, trtype2 (moneyRate = median of the stock btl-started rows with the same trtype, else the
            template's)
  party:    devId, formId, sex, item, level, ballId, seikaku, tokusei, rareType, scaleValue, isOybn per slot;
            explicit moves are kept, and an all-WAZA_NULL slot gets the last four distinct learnset moves at or
            below its level (learnset = the mounted personal_array, W12 by default)
  template: zaRank, megEvolution, lastHand, every ai* flag, view/hearing, talentValue, effortValue, empty slots.
check_rows() is the W6F rule. No game data is written here. Callers stage the bytes on D:.

Fix 18 (2026-12-01, a19/a19b review; the default slot mode, slot='fix18'): a party slot keeps only devId, formId and
level from the source row. Every other slot field (sex, item, ball, nature, ability, IV/EV, rare, scale, oybn) is the
template's filled slot, and the moves are explicit learnset moves (source moves are kept only if all of them are in
the species' learnset). Raw layout: the stock TrainerData never writes a default-valued scalar (0 explicit defaults
in 152,952 tables) and W9_flat_write omits them the same way, so 'explicit zero' would be the non-stock shape.
check_slots() is the W6F rule 'Fix 18 (party_slot)'. slot='fix16' keeps the Fix 16 behaviour for sealed stages.
"""
import copy
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

TEMPLATE = 'Ev_sub_004_010'
KEEP_POKE = ('devId', 'formId', 'sex', 'item', 'level', 'ballId', 'seikaku', 'tokusei', 'rareType', 'scaleValue',
             'isOybn')
KEEP_FIX18 = ('devId', 'formId', 'level')
PROFILE = ('sex', 'item', 'ballId', 'seikaku', 'tokusei', 'talentValue', 'effortValue', 'rareType', 'scaleValue',
           'isOybn')
NULL_DEV, NULL_WAZA = 'DEV_NULL', 'WAZA_NULL'


def _schema():
    import W6C_build as B
    from W9_flat import Schema
    return Schema(B._za(B.TRDATA_BFBS))


def _stock_rows(schema):
    import W6C_build as B
    return schema.decode(B._za(B.L['trdata']))['values']


def _btl_trids(body):
    import W6C_flat as FL
    from W9_flat import Buf
    buf = Buf(body)
    out = set()
    for at in FL._rows(body):
        t = buf.table(at)
        if t.off(1):
            out.add(buf.string(t.field_at(1)))
    return out


def default_personal():
    """The personal_array the t1/p1 routes mount: W12's (its learnsets cover the ported species), else stock."""
    import za_w12_for_w17 as W12
    path = W12.SOURCE / 'romfs/avalon/data/personal_array.bin'
    return path.read_bytes()


def learnsets(personal):
    import W20_moves03 as M
    return {k: v['learnset'] or [] for k, v in M.za_personal(personal).items()}


def level_moves(learn, level, valid):
    """The last four distinct moves learned at or below level (learnset order, later wins), like a wild Pokemon."""
    out = []
    for move, lv, *_ in learn:
        if lv <= level and move in valid:
            if move in out:
                out.remove(move)
            out.append(move)
    return out[-4:]


def money_rates(schema, stock=None):
    import W6C_build as B
    stock = stock or _stock_rows(schema)
    started = _btl_trids(B._za(B.L['btl']))
    by_type = {}
    for r in stock:
        if r['trid'] in started:
            by_type.setdefault(r['trtype'], []).append(r['moneyRate'])
    return {k: int(statistics.median(v)) for k, v in by_type.items()}


def party(row):
    return [row[f'poke{i}'] for i in range(1, 7) if row[f'poke{i}']['devId'] != NULL_DEV]


def move_count(poke):
    return sum(poke[f'waza{i}']['wazaId'] != NULL_WAZA for i in range(1, 5))


def species_learnset(learn, dev_ids, poke):
    dev = dev_ids[poke['devId']]
    return learn.get((dev, poke['formId'])) or learn.get((dev, 0)) or []


def shape_row(row, template, *, learn, dev_ids, waza_names, rates, slot='fix18'):
    """One row in the template's shape (see module doc). learn: {(dev, form): [(move, level, ...)]}."""
    new = copy.deepcopy(template)
    new.update(trid=row['trid'], trtype=row['trtype'], trtype2=row['trtype2'],
               moneyRate=rates.get(row['trtype'], template['moneyRate']))
    empty = next(template[f'poke{i}'] for i in range(6, 0, -1) if template[f'poke{i}']['devId'] == NULL_DEV)
    filled = next(template[f'poke{i}'] for i in range(1, 7) if template[f'poke{i}']['devId'] != NULL_DEV)
    report = []
    for i in range(1, 7):
        src = row[f'poke{i}']
        if src['devId'] == NULL_DEV:
            new[f'poke{i}'] = copy.deepcopy(empty)
            continue
        p = copy.deepcopy(filled)
        p.update({k: copy.deepcopy(src[k]) for k in (KEEP_FIX18 if slot == 'fix18' else KEEP_POKE)})
        ls = species_learnset(learn, dev_ids, src)
        explicit = [src[f'waza{w}']['wazaId'] for w in range(1, 5) if src[f'waza{w}']['wazaId'] != NULL_WAZA]
        learnable = {waza_names[m] for m, *_ in ls if m in waza_names}
        if explicit and (slot != 'fix18' or set(explicit) <= learnable):
            for w in range(1, 5):
                p[f'waza{w}'] = copy.deepcopy(src[f'waza{w}'])
            source = 'explicit'
        else:
            moves = level_moves(ls, src['level'], waza_names)
            if not moves:
                raise ValueError(f'Fix 16: {row["trid"]} slot {i} {src["devId"]} has no learnset move at L{src["level"]}')
            for w in range(1, 5):
                name = waza_names[moves[w - 1]] if w <= len(moves) else NULL_WAZA
                p[f'waza{w}'] = {'wazaId': name, 'isPlusWaza': False}
            source = 'learnset'
        new[f'poke{i}'] = p
        report.append({'dev': src['devId'], 'level': src['level'], 'moves_from': source,
                       'moves': [p[f'waza{w}']['wazaId'] for w in range(1, 5) if p[f'waza{w}']['wazaId'] != NULL_WAZA]})
    return new, report


def shape_rows(body, trids, *, template=TEMPLATE, personal=None, header_only=False, edit=None, slot='fix18'):
    """Re-encode TrainerData with the rows in trids rebuilt in the stock template's shape. Row order and every other
    row stay as decoded (stock rows are checked unchanged). header_only (A/B): template header + the row's party as is.
    edit(row) runs on each rebuilt row (A/B party cuts). Returns (bytes, report)."""
    from W9_flat_write import encode
    schema = _schema()
    value = schema.decode(body)
    rows = value['values']
    stock = _stock_rows(schema)
    stock_ids = {r['trid'] for r in stock}
    tpl, = [r for r in stock if r['trid'] == template]
    if set(trids) & stock_ids:
        raise ValueError('Fix 16: refusing to reshape a stock row')
    enum = {e['name']: e['values'] for e in schema.enums}
    waza_names = dict(enum['pml.common.WazaID'])
    dev_ids = {v: k for k, v in enum['pml.common.DevID'].items()}
    learn = learnsets(personal if personal is not None else default_personal())
    rates = money_rates(schema, stock)
    report, seen = {}, set()
    for i, r in enumerate(rows):
        if r['trid'] not in trids:
            continue
        seen.add(r['trid'])
        if header_only:
            new = copy.deepcopy(tpl)
            new.update(trid=r['trid'], **{f'poke{k}': copy.deepcopy(r[f'poke{k}']) for k in range(1, 7)})
            rep = [{'dev': p['devId'], 'level': p['level'], 'moves_from': 'unchanged'} for p in party(r)]
        else:
            new, rep = shape_row(r, tpl, learn=learn, dev_ids=dev_ids, waza_names=waza_names, rates=rates, slot=slot)
        if edit:
            edit(new)
        rows[i] = new
        report[r['trid']] = {'moneyRate': new['moneyRate'], 'party': rep,
                             'party_after_edit': [p['devId'] for p in party(new)]}
    if seen != set(trids):
        raise ValueError(f'Fix 16: rows not found: {sorted(set(trids) - seen)}')
    out = encode(schema, value)
    back = schema.decode(out)['values']
    if back != rows or [r for r in back if r['trid'] in stock_ids] != stock:
        raise ValueError('Fix 16 TrainerData did not read back')
    return out, {'template': template, 'header_only': header_only, 'rows': report,
                 **({'slot': slot} if slot == 'fix18' else {})}


def check_rows(trdata_body, btl_body):
    """W6F 'Fix 16 (trainer_shape)': every trid that a NEW btl row starts (in the effective TrainerData) has
    moneyRate > 0 and at least one explicit move on every party Pokemon, as all 259 stock btl-started trids do."""
    import W6C_build as B
    schema = _schema()
    rows = {r['trid']: r for r in schema.decode(trdata_body)['values']}
    stock_btl = _btl_trids(B._za(B.L['btl']))
    new = sorted(t for t in _btl_trids(btl_body) - stock_btl if t in rows)
    bad = violations(rows, new)
    return {'checked': len(new), 'bad_count': len(bad), 'bad': bad[:5], 'ok': not bad}


def violations(rows, trids):
    bad = []
    for t in trids:
        r = rows[t]
        why = (['moneyRate 0'] if r['moneyRate'] <= 0 else []) + \
              [f'{p["devId"]} no move' for p in party(r) if not move_count(p)]
        if why:
            bad.append([t, why])
    return bad


def profile(poke):
    return json.dumps([poke[k] for k in PROFILE], sort_keys=True)


def explicit_defaults(body, schema=None):
    """Raw walk of a TrainerData body: count scalar fields written explicitly with their default value. Stock: 0."""
    from W9_flat import Buf, SCALAR_FMT
    schema = schema or _schema()
    b = Buf(body)
    hits = {}

    def walk(t, obj):
        for f in obj['fields']:
            at = t.field_at(f['id'])
            if at is None:
                continue
            ty = f['type']
            if ty['base'] in SCALAR_FMT:
                dv = f['default_real'] if ty['base'] in ('Float', 'Double') else f['default_integer']
                if b.u(SCALAR_FMT[ty['base']], at) == dv:
                    key = obj['name'].split('.')[-1] + '.' + f['name']
                    hits[key] = hits.get(key, 0) + 1
            elif ty['base'] == 'Obj' and not schema.objects[ty['index']]['is_struct']:
                walk(b.table(b.deref(at)), schema.objects[ty['index']])
            elif ty['base'] == 'Vector' and ty['element'] == 'Obj' and not schema.objects[ty['index']]['is_struct']:
                v = b.deref(at)
                for i in range(b.u('I', v)):
                    walk(b.table(b.deref(v + 4 + 4 * i)), schema.objects[ty['index']])
    walk(b.root(), schema.root)
    return hits


def slot_census(schema=None, stock=None):
    """Stock btl-started parties: the slot profiles (non-identity fields) and the moves each species uses."""
    import W6C_build as B
    schema = schema or _schema()
    stock = stock or _stock_rows(schema)
    started = _btl_trids(B._za(B.L['btl']))
    profiles, used = set(), {}
    for r in stock:
        if r['trid'] in started:
            for p in party(r):
                profiles.add(profile(p))
                used.setdefault(p['devId'], set()).update(p[f'waza{w}']['wazaId'] for w in range(1, 5))
    return profiles, used


def slot_violations(rows, trids, *, learn, dev_ids, waza_names, profiles, used):
    """Fix 18 per slot: stock slot profile, moves contiguous from waza1 (>= 1), every move learnable by the species
    (mounted personal_array, any level) or used by a stock btl-started trainer of the same species."""
    bad = []
    for t in trids:
        for i, p in enumerate(party(rows[t]), 1):
            why = []
            if profile(p) not in profiles:
                why.append('profile not stock')
            names = [p[f'waza{w}']['wazaId'] for w in range(1, 5)]
            k = move_count(p)
            if not k or any(n == NULL_WAZA for n in names[:k]):
                why.append('moves not contiguous from waza1')
            learnable = {waza_names[m] for m, *_ in species_learnset(learn, dev_ids, p) if m in waza_names}
            odd = [n for n in names if n != NULL_WAZA and n not in learnable and n not in used.get(p['devId'], ())]
            if odd:
                why.append(f'moves not learnable {odd}')
            if why:
                bad.append([t, i, p['devId'], why])
    return bad


def check_slots(trdata_body, btl_body, personal=None):
    """W6F 'Fix 18 (party_slot)': every party slot of a trid a NEW btl row starts is stock-shaped (slot_violations),
    and the TrainerData raw tables carry no explicit default-valued scalar (stock: none)."""
    import W6C_build as B
    schema = _schema()
    rows = {r['trid']: r for r in schema.decode(trdata_body)['values']}
    new = sorted(t for t in _btl_trids(btl_body) - _btl_trids(B._za(B.L['btl'])) if t in rows)
    enum = {e['name']: e['values'] for e in schema.enums}
    profiles, used = slot_census(schema)
    bad = slot_violations(rows, new, learn=learnsets(personal if personal is not None else default_personal()),
                          dev_ids={v: k for k, v in enum['pml.common.DevID'].items()},
                          waza_names=dict(enum['pml.common.WazaID']), profiles=profiles, used=used)
    raw = explicit_defaults(trdata_body, schema)
    return {'checked': len(new), 'bad_count': len(bad), 'bad': bad[:5], 'explicit_defaults': raw,
            'ok': not bad and not raw}


if __name__ == '__main__':
    # Census only: python -B W6S_trainer_shape.py  (stock btl-started rows vs the rule)
    import W6C_build as B
    rows = {r['trid']: r for r in _stock_rows(_schema())}
    started = sorted(t for t in _btl_trids(B._za(B.L['btl'])) if t in rows)
    schema = _schema()
    enum = {e['name']: e['values'] for e in schema.enums}
    profiles, used = slot_census(schema)
    slots = slot_violations(rows, started, learn=learnsets(default_personal()),
                            dev_ids={v: k for k, v in enum['pml.common.DevID'].items()},
                            waza_names=dict(enum['pml.common.WazaID']), profiles=profiles, used=used)
    print(json.dumps({'stock_btl_trids': len(started), 'violations': violations(rows, started),
                      'fix18_slot_violations': len(slots), 'stock_explicit_defaults': explicit_defaults(B._za(B.L['trdata']))}))
