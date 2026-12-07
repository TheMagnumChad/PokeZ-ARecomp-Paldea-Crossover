"""XS: compose ANY keyed table from several whole-file stages (the general form of XS_trigger_compose). Static only.

Each stage ships a whole copy of a table built from stock (or from another stage). Mounting one copy loses the others'
rows. This tool reads every copy against the base it was built on and composes ONE table:

  * identity = (row key, n): n counts earlier rows with the same key (stock may repeat keys);
  * a stage's rows = rows that differ from its own base (inherited rows say nothing);
  * a stock row may be changed, never removed (refused); a non-stock row of the own base that the stage drops is
    simply not contributed;
  * two stages adding / changing one identity differently -> REFUSED, unless it is a chain edit (the later stage's own
    base held exactly the earlier stage's row: the later one replaces it), or a resolutions file gives the row;
  * output = stock rows in order (changed ones replaced) + added rows (after their anchor when the codec can insert,
    else appended in provider order). The written table is read back and compared.

Tables are data (TABLES below; or --table rel=codec[:key]):
  codec 'trigger'  W6C_trigger rows; key = [kind, params]          (trigger_map_t2, trigger_trainer_battle_global)
  codec 'flat'     W6C_flat row vector; key = the row's field-0 string; stock rows are recognised by position in the
                   preserved stock block (W6C_flat.append keeps it byte-exact), authored rows by W6C_flat.row_tree
                   (npc_talk_data, trainer_btl_data_global, other one-vector tables keyed by a leading name)
  codec 'flag'     W7 flag table; key = flag name, rows are names (event_flag, system_flag)

Interface (XW/VX):  compose(table, stock_bytes, [(name, bytes, own_base_bytes|None)], res=None)
                      -> (bytes, report)   raises Refused on any refusal; report[name] = rows/added/changed/...
                    detect_base(table, rows, candidates) -> (label, cost)   VX find_base rule, acyclic by caller
                    res = {ident_json: row}  (ident_json = json.dumps([key_json, n]); trigger rows as W6C_trigger)

    python -B XS_table_compose.py stack [table ...]    the 22+2 stage stack: rows lost today + composed result
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PV = Path('D:/Games/Paldea/pc-agent-20261114/private')
ZA = PV / 'w9/za/files'
TABLES = {
    'trigger_map': ('ik_event/bin/trigger/map/trigger_map_t2.bin', 'trigger'),
    'trainer_trigger': ('ik_event/bin/trigger/trainer_battle/trigger_trainer_battle_global.bin', 'trigger'),
    'npc_talk_data': ('ik_event/bin/npc_talk_data/npc_talk_data.bin', 'flat'),
    'trainer_btl_data': ('ik_event/bin/event_trainer_battle_data/trainer_btl_data_global.bin', 'flat'),
    'event_flag': ('ik_event/bin/flag/event_flag.bin', 'flag'),
    'system_flag': ('ik_event/bin/flag/system_flag.bin', 'flag'),
}
J = lambda r: json.dumps(r, sort_keys=True, default=str)


class Refused(Exception):
    pass


# ------------------------------------------------------------------------------------------------ codecs
class Trigger:
    insert = True

    def __init__(self, stock):
        import W6C_trigger as T
        import XS_trigger_compose as C
        self.T, self.C, self.stock = T, C, stock

    def rows(self, body):
        rows = self.T.rows(body)
        return [(i, J(r), r) for i, r in zip(self.C.ids(rows), rows)]

    def build(self, order):
        return self.C.build(self.stock, [('base', x) if k == 'base' else ('new', x) for k, x in order])


class Flat:
    insert = False

    def __init__(self, stock):
        import W6C_flat as fl
        from W9_flat import Buf
        self.fl, self.Buf, self.stock = fl, Buf, stock
        self.spos = fl._rows(stock)
        self._cache = {}

    def _key(self, buf, at):
        return buf.string(buf.table(at).field_at(0))

    def rows(self, body):
        h = hashlib.sha256(body).hexdigest()
        if h in self._cache:
            return self._cache[h]
        fl, buf = self.fl, self.Buf(body)
        pos = fl._rows(body)
        shift = len(body) - len(self.stock)
        intact = shift >= 0 and body[shift:] == self.stock      # stock block preserved at the tail (W6C_flat.append)
        smap = {p + shift: j for j, p in enumerate(self.spos)} if intact else {}
        out, seen = [], {}
        for i, at in enumerate(pos):
            k = self._key(buf, at)
            n = seen[k] = seen.get(k, -1) + 1
            if at in smap:
                content, payload = f'stock:{smap[at]}', ('stock', smap[at])
            else:
                try:
                    tree = fl.row_tree(body, i)
                    content, payload = J(tree), ('tree', tree)
                except ValueError:
                    end = pos[i + 1] if i + 1 < len(pos) and pos[i + 1] > at else min(len(body), at + 256)
                    content, payload = 'raw:' + hashlib.sha256(body[at:end]).hexdigest(), ('raw', None)
            out.append(((J(k), n), content, payload))
        self._cache[h] = out
        return out

    def build(self, order):
        rep, new = {}, []
        for k, x in order:
            if k == 'base':
                continue
            if x[0] == 'raw':
                raise Refused('a row the flat decoder cannot re-emit (raw) would have to be written')
            if x[0] == 'stock':
                continue
            if 'at' in (x[2] if len(x) > 2 else {}):
                rep[x[2]['at']] = x[1]
            else:
                new.append(x[1])
        return self.fl.append(self.stock, new, replace_rows=rep)


class Flag:
    insert = False

    def __init__(self, stock):
        import W21_tables as W
        self.names, self.append, self.hash_of, self.bound = W.flag_codec()
        self.stock = stock

    def rows(self, body):
        return [((J(n), 0), 'flag', ('flag', n)) for n in self.names(body)]

    def build(self, order):
        new = [x[1] for k, x in order if k == 'new']
        clash = {}
        for n in self.names(self.stock) + new:
            h = self.hash_of(n)
            if clash.setdefault(h, n) != n:
                raise Refused(f'flag hash clash: {clash[h]} / {n}')
        return self.append(self.stock, new) if new else self.stock


CODECS = {'trigger': Trigger, 'flat': Flat, 'flag': Flag}


def _cached(cls):
    """rows() memoised by content hash (base detection reads every revision once per stage)."""
    raw = cls.rows

    def rows(self, body):
        c = self.__dict__.setdefault('_memo', {})
        h = hashlib.sha256(body).digest()
        if h not in c:
            c[h] = raw(self, body)
        return c[h]
    cls.rows = rows
    return cls


for _c in CODECS.values():
    _cached(_c)


# ------------------------------------------------------------------------------------------------ core
def detect_base(codec, rows, candidates):
    """(label, cost): the candidate whose every identity this table keeps, with the fewest changed rows."""
    have = {i: c for i, c, _ in rows}
    best = None
    for label, body in candidates:
        rr = codec.rows(body)
        if any(i not in have for i, _, _ in rr):
            continue
        cost = sum(have[i] != c for i, c, _ in rr) + len(have) - len(rr)
        if best is None or cost < best[1]:
            best = (label, cost)
    return best


_CODEC = {}


def compose(table, stock, providers, res=None):
    rel, kind = TABLES[table] if table in TABLES else table
    codec = _CODEC.get((kind, hashlib.sha256(stock).digest())) or CODECS[kind](stock)
    _CODEC[(kind, hashlib.sha256(stock).digest())] = codec
    res = res or {}
    srows = codec.rows(stock)
    sids = [i for i, _, _ in srows]
    scont = {i: c for i, c, _ in srows}
    sidx = {i: n for n, i in enumerate(sids)}

    def sub(rows):
        out = []
        for i, c, p in rows:
            k = json.dumps(i)
            if k in res:
                p = ('tree', res[k]) if kind == 'flat' else res[k]
                c = J(res[k])
            out.append((i, c, p))
        return out
    changes, owner, held, slots, report, chained = {}, {}, {}, {}, {}, 0
    for name, body, *own in providers:
        rows = sub(codec.rows(body))
        ob = own[0] if own else None
        parent = {i: c for i, c, _ in sub(codec.rows(ob))} if ob else {}
        ids = {i for i, _, _ in rows}
        gone = [i for i in sids if i not in ids]
        if gone:
            raise Refused(f'{name} removes {len(gone)} stock rows, e.g. {gone[0]}')
        added = changed = new = 0
        anchor = None
        for i, c, p in rows:
            if i in sidx:
                anchor = i
            if parent.get(i) == c or (i in scont and scont[i] == c):
                continue                                               # inherited from its own base / stock
            if i in sidx:
                changed += 1
                if i in changes and changes[i][1] != c:
                    if parent.get(i) == changes[i][1]:
                        chained += 1
                    else:
                        raise Refused(f'stock row {i} changed differently by {changes[i][0]} and {name}')
                changes[i] = (name, c, p)
                continue
            added += 1
            if i in held:
                if held[i][1] == c:
                    continue
                if parent.get(i) != held[i][1]:
                    raise Refused(f'collision {i}: {held[i][0]} and {name} add different rows')
                chained += 1
                held[i] = (name, c, p)                                 # chain edit: replace in place
                continue
            held[i] = (name, c, p)
            slots.setdefault(anchor if codec.insert else '_end', []).append(i)
            new += 1
        report[name] = {'rows': len(rows), 'added': added, 'new_in_merge': new, 'changed_stock': changed}
    order = []
    if codec.insert:
        order += [('new', held[i][2]) for i in slots.get(None, [])]
    for n, i in enumerate(sids):
        if i in changes:
            p = changes[i][2]
            order.append(('new', p if kind != 'flat' else (p[0], p[1], {'at': n})))
        else:
            order.append(('base', n))
        if codec.insert:
            order += [('new', held[x][2]) for x in slots.get(i, [])]
    order += [('new', held[i][2]) for i in slots.get('_end', [])]
    out = codec.build(order)
    want = [scont[sids[x]] if k == 'base' else None for k, x in order]
    got = codec.rows(out)
    if len(got) != len(order) or any(w is not None and g[1] != w for w, g in zip(want, got)):
        raise Refused('composed table did not read back')
    report['_out'] = {'rows': len(got), 'stock_rows': len(sids), 'changed_stock': len(changes),
                      'added': len(held), 'chain_replaced': chained}
    return out, report


# ------------------------------------------------------------------------------------------------ stack audit
def stack(table, res=None):
    """The XS_trigger_resolve stack (22 audited + te-te + ma-compose) for one table: today's loss and the composition."""
    import XS_trigger_resolve as RV
    S = RV.providers()
    rel, kind = TABLES[table]
    stock = (ZA / rel).read_bytes()
    codec = CODECS[kind](stock)
    _CODEC[(kind, hashlib.sha256(stock).digest())] = codec
    romfs = lambda p: Path(str(p)[:-len(S.R)])                      # noqa: E731
    revs = [('stock', stock)]
    for label, p in S.revisions().items():
        f = romfs(p) / rel
        if label != 'stock' and f.is_file() and label not in {n for n, _, _ in S.PROVIDERS}:
            revs.append((label, f.read_bytes()))
    provs, seen_names = [], []
    for name, _fam, path in S.PROVIDERS:
        f = romfs(path) / rel
        if not f.is_file():
            continue
        body = f.read_bytes()
        rows = codec.rows(body)
        cands = revs + [(n, b) for n, b, _ in provs]
        if name in RV.ROOTS:
            base = ('stock', 0)
        else:
            base = detect_base(codec, rows, cands) or ('stock', None)
        own = dict(cands)[base[0]]
        provs.append((name, body, own))
        seen_names.append((name, base))
    # roots for census bases the stages inherit and no provider ships (as XS_trigger_resolve.stack)
    used = [b for _, (b, _) in seen_names if b not in ('stock',) and b not in {n for n, _, _ in provs}]
    roots = []
    for b in dict.fromkeys(used):
        roots.append((f'base {b}', dict(revs)[b], stock))
    at = next((k + 1 for k, (n, _, _) in enumerate(provs) if n in RV.ROOTS), 0)
    provs[at:at] = roots
    # today: a single copy wins (VX/W21 mount); rows another copy holds are lost
    union = {}
    for name, body, _ in provs:
        for i, c, _ in codec.rows(body):
            union.setdefault(i, set()).add(name)
    loss = {name: sum(1 for i in union if i not in {x for x, _, _ in codec.rows(body)}) for name, body, _ in provs}
    best = min(loss.items(), key=lambda kv: kv[1]) if loss else (None, 0)
    out = {'table': rel, 'holders': len([p for p in provs if not p[0].startswith('base ')]),
           'bases': dict(seen_names), 'union_rows': len(union),
           'lost_if_best_copy_wins': {'copy': best[0], 'rows': best[1]},
           'lost_if_ek5_chain_top_wins': loss.get('xs-penny-01')}
    try:
        body, rep = compose(table, stock, provs, res)
        out['composed'] = rep['_out']
        out['refusals'] = 0
        have = {i for i, _, _ in codec.rows(body)}
        out['composed']['missing'] = sum(1 for i in union if i not in have)
    except Refused as e:
        out['refusals'] = 1
        out['first_refusal'] = str(e)
        out['all_refusals'] = refusals(table, stock, provs, res)
    return out


def refusals(table, stock, provs, res=None):
    """Every refusal (compose stops at the first): provider-by-provider, skipping the refused provider each time."""
    found, keep = [], []
    for p in provs:
        try:
            compose(table, stock, keep + [p], res)
            keep.append(p)
        except Refused as e:
            found.append(f'{p[0]}: {e}')
    return found


if __name__ == '__main__':
    if sys.argv[1:2] == ['stack']:
        res_all = {}
        rp = Path('D:/Games/Paldea/temp/xs/tc/table-resolutions.json')
        if rp.is_file():
            res_all = json.loads(rp.read_text(encoding='utf-8'))
        result = {}
        for t in sys.argv[2:] or ['npc_talk_data', 'trainer_btl_data', 'event_flag']:
            r = stack(t, res_all.get(t))
            result[t] = r
            print(t, json.dumps({k: v for k, v in r.items() if k not in ('bases', 'all_refusals')})[:900])
            for x in r.get('all_refusals', [])[:12]:
                print('   REFUSED', x[:200])
        Path('D:/Games/Paldea/temp/xs/tc/table-stack.json').write_text(json.dumps(result, indent=1, default=str),
                                                                       encoding='utf-8')
    else:
        print(__doc__)
