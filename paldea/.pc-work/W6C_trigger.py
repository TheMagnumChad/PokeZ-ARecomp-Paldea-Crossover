"""W6C (Claude, T3 child): typed codec for Z-A ik_event trigger rows (schema pinned from raw bytes, 2026-11-30).

row      = table{ s0: offset -> Trigger }
Trigger  = table{ s0: u32 kind, s1: [str] params, s2: [Branch] }
Branch   = table{ s0: [CondGroup], s1: [CmdGroup] }      (first branch whose conditions hold runs its commands)
CondGroup= table{ s0: [Cond] }                           (groups AND together)
Cond     = table{ s0: str name, s1: u32 op, s2: [str] params }
CmdGroup = table{ s0: [Cmd] }
Cmd      = table{ s0: u32 code, s1: [str] params }
Kinds seen: 1 talk-to-npc [npc], 5 position [pos object], 10 event end [event, '0'], 2 map-in, 12 trainer
victory [btl], 13 trainer defeat [btl], 74 in-battle [btl, n]. Commands: 22 run event, 23 start trainer battle
[btl], 25 give item, 6 warp, 46 sys unlock; the flag-set command code is read from stock (see FLAG_SET).
Read-only decode + build; `python W6C_trigger.py` prints the stock donors and self-checks a round trip."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Buf
from W9_flat_write import Builder
import W6C_flat as F

BIN = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\za\files\ik_event\bin')


def _vec(b, t, slot):
    p = t.field_at(slot)
    if p is None:
        return []
    v = b.deref(p)
    return [v + 4 + 4 * i + b.u('I', v + 4 + 4 * i) for i in range(b.u('I', v))]


def _strs(b, t, slot):
    p = t.field_at(slot)
    if p is None:
        return None
    v = b.deref(p)
    out = []
    for i in range(b.u('I', v)):
        s = v + 4 + 4 * i + b.u('I', v + 4 + 4 * i)
        out.append(b.d[s + 4:s + 4 + b.u('I', s)].decode('utf-8'))
    return out


def _u32(b, t, slot):
    p = t.field_at(slot)
    return None if p is None else b.u('I', p)


def _str(b, t, slot):
    p = t.field_at(slot)
    if p is None:
        return None
    s = b.deref(p)
    return b.d[s + 4:s + 4 + b.u('I', s)].decode('utf-8')


def decode_row(b, at):
    trig = b.table(b.deref(b.table(at).field_at(0)))
    branches = []
    for br in _vec(b, trig, 2):
        bt = b.table(br)
        conds = [[{'name': _str(b, c, 0), 'op': _u32(b, c, 1), 'params': _strs(b, c, 2)}
                  for c in map(b.table, _vec(b, b.table(g), 0))] for g in _vec(b, bt, 0)]
        cmds = [[{'code': _u32(b, c, 0), 'params': _strs(b, c, 1)}
                 for c in map(b.table, _vec(b, b.table(g), 0))] for g in _vec(b, bt, 1)]
        branches.append({'conds': conds, 'cmds': cmds})
    return {'kind': _u32(b, trig, 0), 'params': _strs(b, trig, 1), 'branches': branches}


def rows(data):
    b = Buf(data)
    return [decode_row(b, at) for at in F._rows(data)]


def _svec(b, items):
    return b.vector_of_offsets([b.string(x) for x in items])


def emit_row(b, r):
    def opt(slot, fmt, v):
        return [] if v is None else [(slot, fmt, v)]
    brs = []
    for br in r['branches']:
        cg = [b.table(1, [(0, 'offset', b.vector_of_offsets([
            b.table(3, [(0, 'offset', b.string(c['name']))] + opt(1, 'I', c['op']) +
                    ([] if c['params'] is None else [(2, 'offset', _svec(b, c['params']))])) for c in g]))]) for g in br['conds']]
        mg = [b.table(1, [(0, 'offset', b.vector_of_offsets([
            b.table(2, opt(0, 'I', c['code']) + ([] if c['params'] is None else [(1, 'offset', _svec(b, c['params']))]))
            for c in g]))]) for g in br['cmds']]
        brs.append(b.table(2, [(0, 'offset', b.vector_of_offsets(cg)), (1, 'offset', b.vector_of_offsets(mg))]))
    trig = b.table(3, opt(0, 'I', r['kind']) + ([] if r['params'] is None else [(1, 'offset', _svec(b, r['params']))]) +
                   [(2, 'offset', b.vector_of_offsets(brs))])
    return b.table(1, [(0, 'offset', trig)])


def append(original, new_rows, before=None):
    """Append rows to a trigger table, keeping the original bytes as one untouched block.
    before=None: new rows go last in the row vector (all stages up to w6c-04).
    before=k: new rows are listed ahead of original row k (row data unchanged, only the vector order). W6C yng1-a05:
    stock trigger_global has ONE kind-1 row (index 38), a wildcard (params null, force_condition -> command 3 null)
    that matches every NPC; rows appended after it are never reached by a first-match talk dispatcher."""
    positions = F._rows(original)
    k = len(positions) if before is None else before
    if not 0 <= k <= len(positions):
        raise ValueError(f'insertion index {k} outside 0..{len(positions)}')
    b = Builder(max(1 << 16, 2 * len(original)))
    b.prepend_raw(original, 8)
    base = b.offset()          # original start, measured from the buffer end (trailing pad, if any, follows it)
    added = [emit_row(b, r) for r in new_rows]
    old = [base - p for p in positions]
    out = b.finish(b.table(1, [(0, 'offset', b.vector_of_offsets(old[:k] + added + old[k:]))]))
    shift = len(out) - base
    got = F._rows(out)
    kept = got[:k] + got[k + len(new_rows):]
    if out[shift:shift + len(original)] != original or shift % 8 or kept != [p + shift for p in positions]:
        raise ValueError('original trigger rows changed')
    if rows(out)[k:k + len(new_rows)] != new_rows:
        raise ValueError('added trigger rows did not read back')
    return out


def wildcard_talk_index(data):
    """Index of the stock wildcard kind-1 (talk) row: params null, the first talk row in trigger_global."""
    found = [i for i, r in enumerate(rows(data)) if r['kind'] == 1 and not r['params']]
    if len(found) != 1:
        raise ValueError(f'expected one wildcard talk row, found {found}')
    return found[0]


def find(rel, pred):
    return [(i, r) for i, r in enumerate(rows((BIN / rel).read_bytes())) if pred(r)]


if __name__ == '__main__':
    tb = 'trigger/trainer_battle/trigger_trainer_battle_global.bin'
    for rel, pred in [(tb, lambda r: r['params'] == ['btr_pa_member_01'] or r['params'] == ['btl_npc_main01_0001']),
                      ('trigger/main/trigger_main_04.bin', lambda r: r['kind'] == 1 and r['params'] == ['npc_main_rival_m'])]:
        for i, r in find(rel, pred)[:3]:
            print(rel.split('/')[-1], i, json.dumps(r)[:900])
    from collections import Counter
    k = Counter(r['kind'] for r in rows((BIN / tb).read_bytes()))
    print('trainer_battle kinds', k.most_common())
    codes = Counter((c['code'], len(c['params'] or [])) for r in rows((BIN / tb).read_bytes()) for br in r['branches'] for g in br['cmds'] for c in g)
    print('trainer_battle cmd codes', codes.most_common(20))
    data = (BIN / tb).read_bytes()
    donor = find(tb, lambda r: r['kind'] == 12)[0][1]
    out = append(data, [donor])
    print('round trip ok', len(data), '->', len(out))
