"""XD11: Titan talk/result rows REPLACED in place (no shadow rows ahead), unmounted layers (static; nothing queued).

Why replace: Z-A stock settles first-match-within-a-row (trigger_map_t2 row 110 npc_kitekure_01: a one-time branch
then a fallback branch) and fall-through-on-no-match across rows (rows 36 + 272 npc_A01_r04_0146: gift row, then shop
row). Whether a second row also runs after one matched is NOT settled by stock, so XD10's "ahead" rows could double.
Rewriting the one existing row avoids both questions. Condition gates are emitted in stock shape (one condition per
group; groups AND, per W6C_trigger and stock row 32 npc_main_pa_boss); UW/UN put several conditions in ONE group,
a shape stock uses once (boss row 354/dive) and whose inner semantics are unproven.

  --mode herba : UW's Arven talk row per Titan, the herb branch (the one that sets herb_received) gets
                 cmd 25 [ITEMID_TAKARASUPAISUn, 1] right after that flag set. Out: private/xd/herba-grant-01
  --mode full  : herba + XD10's phase-2 stand-ins (020 Arven branch FIRST in the same row, flee line inside UN's
                 phase-1 result row, Arven appears after phase 1, pld_xd bank, pins.json). Out: private/xd/titan-talk-01
Host side (both): TF_grant.c gifts[] rows, see XD11_herba.md. Usage: XD11_talk.py stage|check --mode herba|full"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XD10_phase2 as P  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUTS = {'herba': PRIV / 'xd/herba-grant-01', 'full': PRIV / 'xd/titan-talk-01'}
# herb per Titan from routes.json (SV scenes) and UW HERB_LINE; SV ItemID enum -> W19 items-07 Z-A slot
HERBA = {'Sweet': ('ITEMID_TAKARASUPAISU1', 1904, 2709), 'Salty': ('ITEMID_TAKARASUPAISU2', 1905, 2710),
         'Sour': ('ITEMID_TAKARASUPAISU3', 1906, 2711), 'Bitter': ('ITEMID_TAKARASUPAISU4', 1907, 2712),
         'Spicy': ('ITEMID_TAKARASUPAISU5', 1908, 2713)}


def stock_shape(conds):
    return [[c] for group in conds for c in group]


def rebuild(original, replace):
    """Re-encode every row; rows keyed (kind, params) in `replace` are swapped. Readback must equal."""
    import W6C_trigger as T
    from W9_flat_write import Builder
    rows = T.rows(original)
    keys = [(r['kind'], tuple(r['params'] or ())) for r in rows]
    for k in replace:
        if keys.count(k) != 1:
            raise ValueError(f'{k}: {keys.count(k)} rows')
    new = [replace.get(k, r) for k, r in zip(keys, rows)]
    b = Builder(max(1 << 16, 2 * len(original)))
    offs = [T.emit_row(b, r) for r in new]
    out = b.finish(b.table(1, [(0, 'offset', b.vector_of_offsets(offs))]))
    if T.rows(out) != new:
        raise ValueError('rebuilt trigger readback differs')
    return out


def build(mode, group):
    import W6C_build as za
    import W6C_trigger as T
    from W9_flat_write import encode

    src = P.inputs(group)
    routes = json.loads(src['routes.json'])
    talk = {(r['kind'], tuple(r['params'] or ())): r for r in T.rows(src[za.MAP_TRIGGER]) if r['kind'] == 1}
    result = {(r['kind'], tuple(r['params'] or ())): r for r in T.rows(src[P.RESULT]) if r['kind'] == 20}
    keys, pins, talk_new, result_new, gifts = {}, [], {}, {}, []

    def say(stem, name, dev=None, speaker=''):
        label = f'msg_{P.BANK}_{stem.split("/")[-1]}_{name}' + (f'_{dev}' if dev else '')
        keys[label] = (stem, name, dev)
        return {'code': 3, 'params': [speaker, P.BANK, label, '1']}

    for r in routes:
        key, k = r['key'], r['key'].lower()
        actor = f'npc_un_arven_{k}'
        row = json.loads(json.dumps(talk[(1, (actor,))]))
        symbol, sv, slot = HERBA[r['herb']]
        gifts.append({'titan': key, 'herb': r['herb'], 'symbol': symbol, 'sv_item': sv, 'za_item': slot})
        give = {'code': 25, 'params': [symbol, '1']}
        hits = 0
        for b in row['branches']:
            b['conds'] = stock_shape(b['conds'])
            cmds = b['cmds'][0]
            at = [i for i, c in enumerate(cmds) if c['code'] == 8 and c['params'] == [r['herb_received'], 'TRUE']]
            if at:
                cmds.insert(at[0] + 1, give)
                hits += 1
        if not hits:
            raise ValueError(f'{key}: no herb branch in UW row')
        p1, terminal = r['phases'][0], r['phases'][-1]
        if mode == 'full':
            gate = [[{'name': 'flag_condition', 'op': 1, 'params': [p1['won_flag']]}],
                    [{'name': 'flag_condition', 'op': 2, 'params': [terminal['won_flag']]}],
                    [{'name': 'flag_condition', 'op': 2, 'params': [r['recovery_complete']]}]]
            stem = f'script/nushi_{k}_020'
            lines = [say(stem, f'nushi_{k}_0020_friend_{n}', speaker=actor) for n in P.FRIEND[key].split()]
            row['branches'].insert(0, {'conds': gate, 'cmds': [lines]})
            res = json.loads(json.dumps(result[(20, (p1['boss'],))]))
            for b in res['branches']:
                b['conds'] = stock_shape(b['conds'])
                b['cmds'][0][:0] = [say('common/btl_set', 'BTL_STRID_SET_Teleport', P.SPECIES[key][0])]
            result_new[(20, (p1['boss'],))] = res
            if key in P.FAR:
                x, y, z = r['phases'][1]['point']['xyz']
                pins.append(dict(id=f'XD_NUSHI_{key}_P2', name=f'XD_NUSHI_{key}_P2', viewed_page=1,
                                 region='paldea', xyz=[round(x, 2), round(y, 2), round(z, 2)],
                                 uv=[x / 5000, 1 + z / 5000], pin_class='titan', art_slot='wa_titan',
                                 icon_type='flying_taxi', reveal_flag=p1['won_flag'], enable_flag=None,
                                 clear_flag=terminal['won_flag'], hidden=False, sv_icon_kind='NUSHI', zoom=None))
        talk_new[(1, (actor,))] = row

    files = {za.MAP_TRIGGER: rebuild(src[za.MAP_TRIGGER], talk_new)}
    if mode == 'full':
        files[P.RESULT] = rebuild(src[P.RESULT], result_new)
        schema = za.Schema(za._za(za.L['placement'] + '.bfbs'))
        tree = schema.decode(src[za.L['placement'] + '.bin'])
        by = {f'npc_un_arven_{r["key"].lower()}': r for r in routes}
        seen = set()
        for grp in tree['values']:
            for row in grp['root']:
                r = by.get(row['id'])
                if r:
                    first = row['appearingConditionList'][0]['element'][0]['param'][0]
                    if first['param'] != [r['phases'][-1]['won_flag']]:
                        raise ValueError(f'{row["id"]}: unexpected appearing condition')
                    first['param'] = [r['phases'][0]['won_flag']]
                    seen.add(row['id'])
        if seen != set(by):
            raise ValueError('missing Arven rows')
        body = encode(schema, tree)
        if schema.decode(body) != tree:
            raise ValueError('placement readback')
        files[za.L['placement'] + '.bin'] = body
        files.update(P.messages(keys))
    return src, files, pins, gifts


def stage(mode, group, out):
    if out.exists():
        raise SystemExit(f'{out} exists; pick a new --out')
    src, files, pins, gifts = build(mode, group)
    for logical, body in files.items():
        f = out / 'romfs' / logical
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)
    if pins:
        (out / 'pins.json').write_text(json.dumps({'pins': pins}, indent=1), encoding='utf-8')
    manifest = {'kind': f'xd-titan-talk-{mode}', 'mounted': False, 'group': group.name, 'gifts': gifts,
                'host_rows': [f'{{"{g["symbol"]}", {g["za_item"]}}}' for g in gifts],
                'inputs': {p: P.sha(b) for p, b in src.items()}, 'files': {p: P.sha(b) for p, b in files.items()}}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    print(f'{out}: {len(files)} romfs files, {len(pins)} pins, gifts {[g["symbol"] for g in gifts]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('stage', 'check'))
    ap.add_argument('--mode', choices=tuple(OUTS), required=True)
    ap.add_argument('--group', type=Path, default=P.GROUP)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    out = a.out or OUTS[a.mode]
    if a.cmd == 'stage':
        stage(a.mode, a.group, out)
    else:
        sys.exit(P.check(a.group, out))


if __name__ == '__main__':
    main()
