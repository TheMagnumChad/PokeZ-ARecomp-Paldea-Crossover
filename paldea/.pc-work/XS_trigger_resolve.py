"""XS: resolutions for the parallel trigger-row edits, so a full-stack compose runs with zero refusals (static).

A resolution is one row per conflicting identity (kind, params, n). apply() writes it into every provider table that
holds that identity (and into the provider's own base), so all providers agree and XS_trigger_compose.compose accepts
them. Before that, every talk row (kind 1) that starts a battle gets the stock pre-battle call (VT's pbc1 rebuild,
W6C_build's wrap), so call-only differences vanish. XS_trigger_compose itself is unchanged.

Resolutions file (D:/Games/Paldea/temp/xs/tc/trigger-resolutions.json, game-derived, stays on D:):
  {"identity json": {"row": <row>, "group", "winner", "rule", "versions": {provider: "kept"|"lost: ..."},
                     "profiles": {"compass": <row>}  (only where a profile needs another trainer id)}}

    python -B XS_trigger_resolve.py build              write the resolutions file from the stack's conflicts
    python -B XS_trigger_resolve.py stack [compass]    compose the whole stack with them (exit 2 on any refusal)
    apply(providers, res, profile='stock')             [(name, bytes, own_base_bytes)] -> same, resolved (for XW/VX)
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W6C_trigger as T  # noqa: E402
import XS_trigger_compose as C  # noqa: E402

RES = Path('D:/Games/Paldea/temp/xs/tc/trigger-resolutions.json')
PRE = C.PRE if hasattr(C, 'PRE') else {'code': 22, 'params': ['PokemonCenterEvent', 'W25C_vs']}
J = lambda r: json.dumps(r, sort_keys=True)

# Group rules, first match wins: (group, identity regex on "kind:params", winners in preference order, rule text).
RULES = [
    ('opening', r'^1:npc_pld_ek_|^10:PokemonCenterEvent:27[56]\d\d$',
     ['xs-penny-01', 'tz-open-06', 'ek5@c87 (shared opening)'],
     'the OK/PK/QF/RF/RN..SU/TF/TZ opening chain (ek5@c87 -> tz-open-06 -> xs-penny-01) supersedes the bare EK5 rows '
     'that EK5_stage --tf21 --wc rebuilt and that ma-compose inherits from its JY stages (pre-OK Mom, mom_up warp); WC '
     'fixed the rival parties (TrainerData/battle tables), not these rows. te-te (rn-open-05 = SU + TE) and tz-open-06 '
     '(SU + TF gifts/heals + TZ) are siblings on rn-open-04: tz wins, the one TE trigger addition is merged (MERGES)'),
    ('arven', r'^1:npc_un_arven_', ['xd herba-grant-01'],
     'XD herba-grant = un-titans-06 aftermath rows in stock condition shape (one condition per group: groups AND, '
     'conditions inside a group OR; UN put all gates in ONE group = OR) + the Herba Mystica grant (cmd 25)'),
    ('gym', r'^1:npc_pld_w25_|^1:npc_pld_w6t_dk_', ['HS r1-tf22', 'HH r1-tf22', 'ET r1-tf21 pg2'],
     'W25b b2 gym tests (menu/host backends) + HS/HH parity win; W25 talk-walk-talk is the v1 talk-backend QA stage, '
     'PG -qa-open drops the test gates for QA, DK/KZ league rows lack the gym-test gate'),
]
# Stages the install mounts that the round-10 audit list lacks (lead R11): two opening tops and MA's composed layer.
PV = Path('D:/Games/Paldea/pc-agent-20261114/private')
EXTRA = [('te-te rn-open-05', 'opening', PV / 'rn-open-05/mods/ek5/romfs/ik_event/bin/trigger/map/trigger_map_t2.bin'),
         ('ma-compose-01', 'MA', PV / 'ma/compose-01/romfs/ik_event/bin/trigger/map/trigger_map_t2.bin')]


def merge_lend(vers, row):
    """houndoom_cl: tz-open-06's row + TE's lend marker (8 TE_LEND_ON_hnd TRUE) in the stand-in battle branch."""
    te = vers.get('te-te rn-open-05')
    if not te:
        return row
    out = json.loads(J(row))
    for bt, bw in zip(te[0]['branches'], out['branches']):
        if J(bt['conds']) != J(bw['conds']):
            continue
        for gt, gw in zip(bt['cmds'], bw['cmds']):
            for k, c in enumerate(gt):
                if c.get('code') == 8 and c not in gw:
                    nxt = gt[k + 1] if k + 1 < len(gt) else None
                    gw.insert(gw.index(nxt) if nxt in gw else len(gw), c)
    return out


MERGES = {'1:npc_pld_ek_houndoom_cl': merge_lend}


def providers():
    """XS_trigger_stack.PROVIDERS + EXTRA (in-process only; the audit module is not edited)."""
    import XS_trigger_stack as S
    have = {n for n, _, _ in S.PROVIDERS}
    S.PROVIDERS.extend(e for e in EXTRA if e[0] not in have and e[2].is_file())
    return S


# Root providers: their rows ARE a census revision, so base detection would read them as contributing nothing (the
# W6T shared -pbc store equals w6t-03-t1-r2-tf21). They are composed over stock.
ROOTS = {'w6t-paldea-trainers (shared)'}
# KZ's compass profile battles the _opt1 trainers; the stock profile the plain ids.
PROFILE_IDS = {'compass': ('KZ league-02-tf7-kz01', re.compile(r'^(btl_pld_w6t_dk_\w+?)(_opt1)?$'))}


def label(identity):
    (key, _n) = identity
    kind, params = json.loads(key)
    return f'{kind}:' + ':'.join(map(str, params or []))


def pbc(row):
    """Kind-1 battle branches get the stock pre-battle call before command 23 (VT13/14, W6C_build tf21+)."""
    if row['kind'] != 1:
        return row
    out, hit = json.loads(J(row)), False
    for b in out['branches']:
        for g in b['cmds']:
            for i, c in enumerate(g):
                if c.get('code') == 23 and not any(x.get('code') == 22 and x.get('params') == PRE['params'] for x in g[:i]):
                    g.insert(i, json.loads(J(PRE)))
                    hit = True
                    break
    return out if hit else row


def battles(row):
    return [c['params'][0] for b in row['branches'] for g in b['cmds'] for c in g if c.get('code') == 23 and c.get('params')]


def rebuild(raw, sub, stock_rows=None):
    """Bytes with rows replaced: sub(identity, row) -> row; untouched rows keep their original bytes."""
    rows = T.rows(raw)
    order, changed = [], 0
    for n, (i, r) in enumerate(zip(C.ids(rows), rows)):
        new = sub(i, r)
        if J(new) != J(r):
            order.append(('new', new))
            changed += 1
        else:
            order.append(('base', n))
    return (C.build(raw, order) if changed else raw), changed


def apply(providers, res, profile='stock', call=True, stock=None):
    """[(name, bytes, own_base_bytes|None)] -> resolved list; every holder of a resolved identity ships the same row."""
    srows = {i: J(r) for i, r in zip(C.ids(T.rows(stock)), T.rows(stock))} if stock else {}

    def sub(i, r):
        k = json.dumps(i)
        if k in res:
            return res[k].get('profiles', {}).get(profile, res[k]['row'])
        if call and srows.get(i) != J(r):
            return pbc(r)
        return r
    out = []
    for name, data, *own in providers:
        o = own[0] if own else None
        out.append((name, rebuild(data, sub)[0], rebuild(o, sub)[0] if o else None))
    return out


def conflicts():
    """identity -> {provider: (row, parent_row)} over the audited stack, after pbc + chain drop (>1 version left)."""
    S = providers()
    stock = T.rows(S.STOCK.read_bytes())
    sids = C.ids(stock)
    revs = {k: T.rows(p.read_bytes()) for k, p in S.revisions().items() if Path(p).is_file()}
    contrib, bases = defaultdict(dict), {}
    for name, _fam, path in S.PROVIDERS:
        if not path.is_file():
            continue
        rows = T.rows(path.read_bytes())
        _, base, own = S.own_base(name, rows, revs)
        bases[name] = base
        add, chg = C.delta(name, rows, sids, stock, own)
        parent = {i: x for i, x in zip(C.ids(own), own)}
        for i, r in [(i, r) for _, i, r in add] + list(chg.items()):
            p = parent.get(i)
            contrib[i][name] = (pbc(r), pbc(p) if p else None)
    out = {}
    for i, d in contrib.items():
        drop = {a for a in d for b in d if a != b and d[b][1] is not None and J(d[b][1]) == J(d[a][0])}
        left = {n: v for n, v in d.items() if n not in drop}
        if len({J(r) for r, _ in left.values()}) > 1:
            out[i] = left
    return out, bases


def build():
    conf, bases = conflicts()
    res, unresolved = {}, []
    for i, vers in conf.items():
        lab = label(i)
        rule = next((r for r in RULES if re.search(r[1], lab)), None)
        win = next((w for w in (rule[2] if rule else []) if w in vers), None)
        if not win:
            unresolved.append(lab)
            continue
        row = MERGES[lab](vers, vers[win][0]) if lab in MERGES else vers[win][0]
        wb = {J(b) for b in row['branches']}
        rec = {'row': row, 'group': rule[0], 'winner': win + (' + merged' if lab in MERGES else ''), 'rule': rule[3],
               'versions': {}}
        for n, (r, _) in vers.items():
            lost = [b for b in r['branches'] if J(b) not in wb]
            rec['versions'][n] = 'kept' if J(r) == J(row) else f'lost {len(lost)} of {len(r["branches"])} branches'
        prov, pat = PROFILE_IDS['compass']
        if prov in vers and battles(vers[prov][0]) != battles(row):
            alt = {m.group(1) + '_opt1' for b in battles(vers[prov][0]) for m in [pat.match(b)] if m and m.group(2)}
            if alt:
                rec['profiles'] = {'compass': json.loads(re.sub(r'"(btl_pld_w6t_dk_\w+?)"',
                                                                lambda m: f'"{m.group(1)}_opt1"' if m.group(1) + '_opt1' in alt else m.group(0),
                                                                json.dumps(row)))}
        res[json.dumps(i)] = rec
    if unresolved:
        raise SystemExit('unresolved: ' + ', '.join(unresolved))
    RES.write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res, bases


def stack(profile='stock'):
    """The audited stack (XS_trigger_stack.PROVIDERS + EXTRA, own bases detected) composed over stock, resolved."""
    S = providers()
    res = json.loads(RES.read_text(encoding='utf-8'))
    stock = S.STOCK.read_bytes()
    revs_p = S.revisions()
    revs = {k: T.rows(p.read_bytes()) for k, p in revs_p.items() if Path(p).is_file()}
    provs, census_bases = [], []
    for name, _fam, path in S.PROVIDERS:
        if path.is_file():
            data = path.read_bytes()
            base = 'stock' if name in ROOTS else S.own_base(name, T.rows(data), revs)[1]
            provs.append((name, data, Path(revs_p[base]).read_bytes()))
            if base not in ('stock',) and base not in {n for n, _, _ in S.PROVIDERS} and base not in census_bases:
                census_bases.append(base)
    # A census base (e.g. w6t-03-t1-f3-r2-tf20, the 19 f3 trainers) is a lower layer the stages inherit and no
    # provider ships: compose it as a root right after the roots, so its rows are served once.
    # Same trainer in two W6T revisions: the root (shared -pbc store) row wins, then the newer tf revision's.
    tf = lambda b: int(re.search(r'tf(\d+)', b).group(1)) if re.search(r'tf(\d+)', b) else 0
    held = {}
    for n, d, _ in provs:
        if n in ROOTS:
            held.update({i: r for i, r in zip(C.ids(T.rows(d)), T.rows(d))})
    roots = []
    for b in sorted(census_bases, key=tf, reverse=True):
        raw = rebuild(Path(revs_p[b]).read_bytes(), lambda i, r: held.get(i, r))[0]
        held.update({i: r for i, r in zip(C.ids(T.rows(raw)), T.rows(raw)) if i not in held})
        roots.append((f'base {b}', raw, stock))
    at = max(i for i, (n, _, _) in enumerate(provs) if n in ROOTS) + 1
    provs[at:at] = roots
    resolved = apply(provs, res, profile, stock=stock)
    out, rep = C.compose(stock, resolved)
    have = set(C.ids(T.rows(out)))                      # coverage: every identity any provider ships is served
    missing = {n: [i for i in C.ids(T.rows(d)) if i not in have] for n, d, _ in resolved}
    rep['_out']['missing_identities'] = {n: len(v) for n, v in missing.items() if v}
    rep['_out']['union_identities'] = len({i for _, d, _ in resolved for i in C.ids(T.rows(d))})
    return out, rep


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['build']:
        res, _ = build()
        from collections import Counter
        print(len(res), 'resolutions', dict(Counter(v['group'] for v in res.values())), '->', RES)
    elif cmd == ['stack']:
        prof = sys.argv[2] if len(sys.argv) > 2 else 'stock'
        try:
            out, rep = stack(prof)
        except C.Refused as e:
            print('REFUSED', e)
            sys.exit(2)
        for n, v in rep.items():
            print(f'{n:34} {v}')
    else:
        print(__doc__)
