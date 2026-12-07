"""W6L (Fix 19, Claude T3 child, 2026-12-01): legal trainer parties for every generator that appends trainer battles.

a20b/a20c review. a20c (Distan's whole row, only s14 ours) battles. a20b (Distan's whole row, only poke1 Binacle ->
Spinarak, Distan's moves Water Gun/Bubble Beam kept) stalls. The pack-mapped reads after cmn_pokeball_dummy_00 are
the same in both (ee120_1, m_short_npc, AttachATK, the three party wild_single records, pm0714 trslp, the same ew/es
move effects) except wild_single0167 vs 0688, so the stall is in battle logic, not a missing load.

The hypothesis "Spinarak has no stock trainer data" is refuted statically:
  * stock btl-started trainer Ev_m03_1300 leads with Spinarak L16 (Absorb, Infestation, Shadow Sneak, X-Scissor);
    DEV_ITOMARU appears in 7 stock TrainerData rows;
  * every species-keyed table that is mounted or decoded (stock personal_array, poke_model_param,
    poke_movement_param, poke_resource_table catalogue, the W12 copies of all four, the W16 wild_single and
    chara_anime catalogues, W9's 297 decoded tables) has Spinarak exactly as stock, and none of them has Binacle
    without Spinarak.
What a20b does break is move legality: Water Gun and Bubble Beam are not in Spinarak's learnable set (learnset, TM,
egg or reminder moves), and all 3,484 moves in stock btl-started parties are in their species' learnable set.

Separately, the W12 species (Tarountula pm1022, a17a) never load in a trainer party: the party build reads the
species' pm folder pack (stock: wild_single -> pm####_00_00 pack), and a loose W12 species gives only its
trpokecfg, never its trmdt or model. The W12 files exist. The pack directory (arc/data.trpfd) has no entry for
them, so a trainer party can only use species with a stock Z-A pack (stock personal 'present') until W12 solves
the trainer-side load.

legalize_rows(body, trids) applies both rules to the named TrainerData rows:
  * a move outside the species' learnable set (mounted personal_array: learnset + TM + egg + reminder) is
    rejected, and the slot gets the last four distinct learnset moves at or below its level (W6S.level_moves);
  * W12-only slots (species not 'present' in the stock personal_array) are dropped and the party is compacted.
    A party with no stock-pack species is an error; give that trainer a stock lead.
check_rows(trdata, btl) is the W6F rule 'Fix 19 (party_legal)'. All 259 stock btl-started trids pass it.
census() lists what our generators' TrainerData outputs need. No game data is written here; callers stage the bytes
on D:.
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

NULL_DEV, NULL_WAZA = 'DEV_NULL', 'WAZA_NULL'
PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private')
OUR_OUTPUTS = {   # TrainerData outputs of the W6 generators (read-only census)
    'w6 (AD opening rosters)': 'w6/overlay/mods/w6-opening-rosters',
    'w6t-03 (W6T Paldea)': 'w6t-03/overlay/mods/w6t-paldea-trainers',
    'w6t-c02 (W6T Compass)': 'w6t-c02/overlay/mods/w6t-paldea-trainers-compass',
    'w6t-dlc-02 (W6T DLC)': 'w6t-dlc-02/overlay/mods/paldea-w6t-dlc-02',
    'w6t-dlc-c02 (W6T DLC Compass)': 'w6t-dlc-c02/overlay/mods/paldea-w6t-dlc-c02',
    'EC (DLC trainers)': 'chatgpt/EC',
}
TRDATA_REL = 'romfs/world/ik_data/trainer/trdata/trdata_array.bin'
_CACHE = {}


def _schema():
    import W6S_trainer_shape as W6S
    if 'schema' not in _CACHE:
        _CACHE['schema'] = W6S._schema()
    return _CACHE['schema']


def _enums(schema):
    enum = {e['name']: e['values'] for e in schema.enums}
    return ({v: k for k, v in enum['pml.common.DevID'].items()}, dict(enum['pml.common.WazaID']))


def stock_personal():
    """{(dev, form): row} of the stock Z-A personal_array (read-only, from the game image)."""
    if 'stock' not in _CACHE:
        import BO_moves as bo
        import W20_moves03 as M
        _CACHE['stock'] = M.za_personal(bo.read_members(bo.IMAGES['za'], [M.PERSONAL])[M.PERSONAL])
    return _CACHE['stock']


def mounted_personal(raw=None):
    import W20_moves03 as M
    import W6S_trainer_shape as W6S
    return M.za_personal(raw if raw is not None else W6S.default_personal())


def _row(table, dev, form):
    return table.get((dev, form)) or table.get((dev, 0))


def learnable(table, dev, form):
    """Learnset + TM + egg + reminder moves (ids) of one species/form."""
    r = _row(table, dev, form)
    if not r:
        return set()
    return ({m for m, *_ in (r['learnset'] or [])} | set(r['tm'] or []) | set(r['egg'] or [])
            | set(r['reminder'] or []))


def has_stock_pack(dev, form, packed=frozenset()):
    """True when the species/form is 'present' in the stock Z-A personal_array, i.e. ships a stock pm pack, or
    (opt-in) when `packed` (W12P: w12p_packed()) lists it as a registered W12P folder pack."""
    if (dev, form) in packed:
        return True
    r = _row(stock_personal(), dev, form)
    return bool(r and r['present'])


def w12p_packed(revision=None):
    """{(dev, form)} that a W12P revision packs (W12P_pack.py). Only valid with the W12P host merge on.
    Folder -> (dev, form) through the W12 poke_resource_table catalogue of the pack source (W12Q: covers W18 and
    the >1010 remapped slots, which species-keys model_folder does not)."""
    import W12Q_coverage as Q
    packed, _, _ = Q.packed_forms(revision or Q.P.REVISION, Q.folder_forms(Q.source_romfs(revision or Q.P.REVISION)))
    return frozenset(packed)


def _party(row):
    return [row[f'poke{i}'] for i in range(1, 7) if row[f'poke{i}']['devId'] != NULL_DEV]


def slot_problems(poke, *, dev_ids, waza_names, mounted, packed=frozenset()):
    dev, form = dev_ids[poke['devId']], poke['formId']
    why = []
    if not has_stock_pack(dev, form, packed):
        why.append('no stock pack (W12-only species: trainer party never loads it)')
    ok = learnable(mounted, dev, form) | learnable(stock_personal(), dev, form)
    names = {v: k for k, v in waza_names.items()}
    odd = [p['wazaId'] for p in (poke[f'waza{w}'] for w in range(1, 5))
           if p['wazaId'] != NULL_WAZA and names.get(p['wazaId']) not in ok]
    if odd:
        why.append(f'moves not learnable {odd}')
    return why


def legalize_row(row, *, dev_ids, waza_names, mounted, drop_w12=True, packed=frozenset()):
    """Fix 19 on one row (in place): illegal moves -> level moves, W12-only slots dropped and the party compacted."""
    import W6S_trainer_shape as W6S
    names = {v: k for k, v in waza_names.items()}
    learn = {k: v['learnset'] or [] for k, v in mounted.items()}
    empty = next(copy.deepcopy(row[f'poke{i}']) for i in range(6, 0, -1) if row[f'poke{i}']['devId'] == NULL_DEV) \
        if any(row[f'poke{i}']['devId'] == NULL_DEV for i in range(1, 7)) else None
    keep, report = [], []
    for i in range(1, 7):
        p = row[f'poke{i}']
        if p['devId'] == NULL_DEV:
            continue
        dev, form = dev_ids[p['devId']], p['formId']
        if drop_w12 and not has_stock_pack(dev, form, packed):
            report.append({'slot': i, 'dev': p['devId'], 'action': 'dropped (W12-only species)'})
            continue
        ok = learnable(mounted, dev, form) | learnable(stock_personal(), dev, form)
        moves = [p[f'waza{w}']['wazaId'] for w in range(1, 5) if p[f'waza{w}']['wazaId'] != NULL_WAZA]
        if not moves or any(names.get(m) not in ok for m in moves):
            ls = learn.get((dev, form)) or learn.get((dev, 0)) or []
            new = W6S.level_moves(ls, p['level'], waza_names)
            if not new:
                raise ValueError(f'Fix 19: {row["trid"]} slot {i} {p["devId"]} has no learnset move at L{p["level"]}')
            for w in range(1, 5):
                p[f'waza{w}'] = {'wazaId': waza_names[new[w - 1]] if w <= len(new) else NULL_WAZA,
                                 'isPlusWaza': False}
            report.append({'slot': i, 'dev': p['devId'], 'action': 'moves -> level moves',
                           'from': moves, 'to': [waza_names[m] for m in new]})
        keep.append(p)
    if not keep:
        raise ValueError(f'Fix 19: {row["trid"]} has no stock-pack species; give it a stock lead')
    if len(keep) < len(_party(row)):
        if empty is None:
            raise ValueError(f'Fix 19: {row["trid"]} has no empty slot to copy')
        for i in range(1, 7):
            row[f'poke{i}'] = keep[i - 1] if i <= len(keep) else copy.deepcopy(empty)
    return report


def legalize_rows(body, trids, *, personal=None, drop_w12=True, edit=None, packed=frozenset()):
    """Fix 19 on the named TrainerData rows; every other row (and every stock row) is left as it is."""
    from W9_flat_write import encode
    schema = _schema()
    value = schema.decode(body)
    rows = value['values']
    dev_ids, waza_names = _enums(schema)
    mounted = mounted_personal(personal)
    report, seen = {}, set()
    for r in rows:
        if r['trid'] not in trids:
            continue
        seen.add(r['trid'])
        if edit:
            edit(r)
        report[r['trid']] = {'changes': legalize_row(r, dev_ids=dev_ids, waza_names=waza_names, mounted=mounted,
                                                     drop_w12=drop_w12, packed=packed),
                             'party': [{'dev': p['devId'], 'level': p['level'],
                                        'moves': [p[f'waza{w}']['wazaId'] for w in range(1, 5)
                                                  if p[f'waza{w}']['wazaId'] != NULL_WAZA]} for p in _party(r)]}
    if seen != set(trids):
        raise ValueError(f'Fix 19: rows not found: {sorted(set(trids) - seen)}')
    out = encode(schema, value)
    if schema.decode(out)['values'] != rows:
        raise ValueError('Fix 19 TrainerData did not read back')
    return out, {'rows': report, 'drop_w12': drop_w12}


def violations(rows, trids, *, dev_ids, waza_names, mounted, packed=frozenset()):
    bad = []
    for t in trids:
        for i, p in enumerate(_party(rows[t]), 1):
            why = slot_problems(p, dev_ids=dev_ids, waza_names=waza_names, mounted=mounted, packed=packed)
            if why:
                bad.append([t, i, p['devId'], why])
    return bad


def check_rows(trdata_body, btl_body, personal=None, packed=frozenset()):
    """W6F 'Fix 19 (party_legal)': every party slot of a trid that a NEW btl row starts has a stock-pack species and
    only moves in its learnable set (as all 3,484 stock btl-started moves are)."""
    import W6C_build as B
    import W6S_trainer_shape as W6S
    schema = _schema()
    rows = {r['trid']: r for r in schema.decode(trdata_body)['values']}
    new = sorted(t for t in W6S._btl_trids(btl_body) - W6S._btl_trids(B._za(B.L['btl'])) if t in rows)
    dev_ids, waza_names = _enums(schema)
    bad = violations(rows, new, dev_ids=dev_ids, waza_names=waza_names, mounted=mounted_personal(personal),
                     packed=packed)
    return {'checked': len(new), 'bad_count': len(bad), 'bad': bad[:5], 'bad_trids': sorted({b[0] for b in bad}),
            'ok': not bad, **({'w12p_packed': sorted(packed)} if packed else {})}


def stock_census():
    """All stock btl-started trids against the rule (expected: 0 violations)."""
    import W6C_build as B
    import W6S_trainer_shape as W6S
    schema = _schema()
    rows = {r['trid']: r for r in W6S._stock_rows(schema)}
    started = sorted(t for t in W6S._btl_trids(B._za(B.L['btl'])) if t in rows)
    dev_ids, waza_names = _enums(schema)
    moves = sum(1 for t in started for p in _party(rows[t]) for w in range(1, 5) if p[f'waza{w}']['wazaId'] != NULL_WAZA)
    bad = violations(rows, started, dev_ids=dev_ids, waza_names=waza_names, mounted=stock_personal())
    return {'stock_btl_trids': len(started), 'moves': moves, 'violations': len(bad), 'bad': bad[:5]}


def census(outputs=None):
    """Our generators' TrainerData rows (non-stock trids): W12-only species and illegal moves, per output."""
    import W6S_trainer_shape as W6S
    schema = _schema()
    stock_ids = {r['trid'] for r in W6S._stock_rows(schema)}
    dev_ids, waza_names = _enums(schema)
    mounted = mounted_personal()
    out = {}
    for name, rel in (outputs or OUR_OUTPUTS).items():
        path = PRIVATE / rel / TRDATA_REL
        if not path.exists():
            out[name] = 'absent'
            continue
        rows = {r['trid']: r for r in schema.decode(path.read_bytes())['values'] if r['trid'] not in stock_ids}
        w12, illegal, w12_lead, no_stock = {}, 0, 0, 0
        for t, r in rows.items():
            party = _party(r)
            flags = [slot_problems(p, dev_ids=dev_ids, waza_names=waza_names, mounted=mounted) for p in party]
            for p, why in zip(party, flags):
                if any(w.startswith('no stock pack') for w in why):
                    w12[p['devId']] = w12.get(p['devId'], 0) + 1
                illegal += any(w.startswith('moves not learnable') for w in why)
            if party and any(w.startswith('no stock pack') for w in flags[0]):
                w12_lead += 1
            if party and all(any(w.startswith('no stock pack') for w in f) for f in flags):
                no_stock += 1
        out[name] = {'trids': len(rows), 'w12_only_species': len(w12), 'w12_only_slots': sum(w12.values()),
                     'w12_lead_trids': w12_lead, 'all_w12_trids': no_stock, 'illegal_move_slots': illegal,
                     'top_w12': sorted(w12.items(), key=lambda kv: -kv[1])[:8]}
    return out


if __name__ == '__main__':
    # Census only: python -B W6L_party_legal.py  (stock btl-started rows vs the rule + our generator outputs)
    print(json.dumps({'stock': stock_census(), 'ours': census()}, indent=1))
