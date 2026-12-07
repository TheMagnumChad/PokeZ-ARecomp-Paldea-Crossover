"""XD10 item 2: phase-2 stand-ins as an UNMOUNTED layer (static; nothing queued).
  flee beat : a kind-20 row per phase-1 boss, listed AHEAD of UN's row, same gate: system line
              "<Titan> fled from battle!" (SV btl_set Teleport, species name from SV monsname) + UN's own commands.
              The despawn is UN's spawner gate (won_flag FALSE), which this keeps.
  Arven     : the W24/UN Arven NPC already stands at SV's 030 friend spot, which is the phase-2 point
              (0.4-9 m for all five). Its appearing condition moves from "terminal won" to "phase-1 won"; a kind-1 talk
              row ahead of UW's says SV's nushi_<x>_020 friend lines while the terminal flag is FALSE, then copies
              every UW branch unchanged (first-match dispatch).
  marker    : pins.json rows in XG35's pin format (pin_class titan, reveal = phase-1 won, clear = terminal won) at the
              phase-2 point for HAGANE/JIMEN/DRAGON. XG's host map draws them; no stock Z-A data carries a
              world objective pin.
Inputs are the files the XD Klawf chain group serves (cgroup with un-titans-06); manifest records their sha256.
Usage: XD10_phase2.py stage [--group DIR] [--out DIR] | check [--group DIR] [--out DIR]"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

ROUTES = Path('D:/Games/Paldea/pc-agent-20261114/private/un/titans-06-stock/routes.json')
GROUP = Path('D:/Games/Paldea/shared-build/store/cgroup@1f631653b6')
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xd/phase2-standin-01')
BANK = 'pld_xd'
RESULT = 'ik_event/bin/trigger/boss_battle/trigger_boss_battle_global.bin'
SPECIES = {'IWA': [962], 'HIKOU': [959], 'HAGANE': [944], 'JIMEN': [986, 978], 'DRAGON': [931]}
FRIEND = {'IWA': '01 02 03 05', 'HIKOU': '01 02 03 05', 'HAGANE': '01 02 03 05', 'JIMEN': '01 02 03 05',
          'DRAGON': '01 02'}
FAR = ('HAGANE', 'JIMEN', 'DRAGON')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def paths():
    import W6C_build as za
    return [RESULT, za.MAP_TRIGGER, za.L['placement'] + '.bin']


def inputs(group):
    out = {}
    for p in paths():
        f = group / 'romfs' / p
        if not f.exists():
            raise SystemExit(f'group does not serve {p}')
        out[p] = f.read_bytes()
    out['routes.json'] = ROUTES.read_bytes()
    return out


def messages(keys):
    """keys: {label: (stem, sv_label, species dev or None)} -> bank files for every language."""
    from EK5_stage import LANGS
    from W17_msg import Msg, write_dat, write_tbl
    from W7S_convert import LIVE_VERIFIED, convert_units, za_census
    from W9_archive import Game

    census, _ = za_census()
    allowed = (set(census) | LIVE_VERIFIED) - {0x0101, 0x0102}
    files = {}
    with Game('violet') as g:
        for lang in LANGS:
            def bank(stem):
                base = f'message/dat/{lang}/{stem}'
                return Msg(g.read(base + '.dat'), g.read(base + '.tbl'))
            cache, names = {}, bank('common/monsname')
            lines = []
            for label, (stem, name, dev) in keys.items():
                if stem not in cache:
                    cache[stem] = bank(stem)
                entry = cache[stem].get(name)
                if entry is None:
                    raise ValueError(f'missing {lang}/{stem}/{name}')
                units, out, i = entry[0], [], 0
                species = [c for c in names.get(f'MONSNAME_{dev}')[0] if c] if dev else []
                while i < len(units):
                    if units[i] == 0x10 and i + 2 < len(units):
                        end = i + 2 + units[i + 1]
                        out.extend(species if units[i + 2] == 0x0102 and dev else units[i:end])
                        i = end
                    else:
                        out.append(units[i])
                        i += 1
                lines.append((convert_units(out, allowed)[0], 0))
            dat, tbl = write_dat(lines), write_tbl([*keys, f'msg_{BANK}_max'])
            if not Msg(dat, tbl).roundtrip_ok(dat, tbl):
                raise ValueError(f'bank round trip {lang}')
            target = f'ik_message/dat/{lang}/script/{BANK}'
            files.update({target + '.dat': dat, target + '.tbl': tbl})
    return files


def build(group):
    import W6C_build as za
    import W6C_trigger as T
    from W9_flat_write import encode

    src = inputs(group)
    routes = json.loads(src['routes.json'])
    keys, pins = {}, []

    def say(stem, name, dev=None, speaker=''):
        label = f'msg_{BANK}_{stem.split("/")[-1]}_{name}' + (f'_{dev}' if dev else '')
        keys[label] = (stem, name, dev)
        return {'code': 3, 'params': [speaker, BANK, label, '1']}

    result_rows = T.rows(src[RESULT])
    talk_rows = T.rows(src[za.MAP_TRIGGER])
    flee, talk = [], []
    for r in routes:
        key, k = r['key'], r['key'].lower()
        p1, terminal = r['phases'][0], r['phases'][-1]
        old = [x for x in result_rows if x['kind'] == 20 and x['params'] == [p1['boss']]]
        if len(old) != 1:
            raise ValueError(f'{key}: expected one UN result row for {p1["boss"]}, got {len(old)}')
        lines = [say('common/btl_set', 'BTL_STRID_SET_Teleport', dev) for dev in SPECIES[key][:1]]
        flee.append({'kind': 20, 'params': [p1['boss']], 'branches': [
            {'conds': b['conds'], 'cmds': [lines + b['cmds'][0]]} for b in old[0]['branches']]})
        actor = f'npc_un_arven_{k}'
        uw = [x for x in talk_rows if x['kind'] == 1 and x['params'] == [actor]]
        if len(uw) != 1:
            raise ValueError(f'{key}: expected one UW talk row for {actor}, got {len(uw)}')
        gate = [{'name': 'flag_condition', 'op': 1, 'params': [p1['won_flag']]},
                {'name': 'flag_condition', 'op': 2, 'params': [terminal['won_flag']]},
                {'name': 'flag_condition', 'op': 2, 'params': [r['recovery_complete']]}]
        stem = f'script/nushi_{k}_020'
        cmds = [say(stem, f'nushi_{k}_0020_friend_{n}', speaker=actor) for n in FRIEND[key].split()]
        talk.append({'kind': 1, 'params': [actor], 'branches': [{'conds': [gate], 'cmds': [cmds]}, *uw[0]['branches']]})
        if key in FAR:
            x, y, z = r['phases'][1]['point']['xyz']
            pins.append(dict(id=f'XD_NUSHI_{key}_P2', name=f'XD_NUSHI_{key}_P2', viewed_page=1, region='paldea',
                             xyz=[round(x, 2), round(y, 2), round(z, 2)], uv=[x / 5000, 1 + z / 5000],
                             pin_class='titan', art_slot='wa_titan', icon_type='flying_taxi',
                             reveal_flag=p1['won_flag'], enable_flag=None, clear_flag=terminal['won_flag'],
                             hidden=False, sv_icon_kind='NUSHI', zoom=None))

    def ahead(raw, new, first_of):
        rows = T.rows(raw)
        at = min(i for i, x in enumerate(rows) if (x['kind'], tuple(x['params'] or ())) in first_of)
        return T.append(raw, new, before=at)

    files = {
        RESULT: ahead(src[RESULT], flee, {(20, tuple(x['params'])) for x in flee}),
        za.MAP_TRIGGER: ahead(src[za.MAP_TRIGGER], talk, {(1, tuple(x['params'])) for x in talk}),
    }
    schema = za.Schema(za._za(za.L['placement'] + '.bfbs'))
    tree = schema.decode(src[za.L['placement'] + '.bin'])
    by = {f'npc_un_arven_{r["key"].lower()}': r for r in routes}
    seen = set()
    for group_ in tree['values']:
        for row in group_['root']:
            r = by.get(row['id'])
            if not r:
                continue
            cond, = row['appearingConditionList']
            first = cond['element'][0]['param'][0]
            if first['param'] != [r['phases'][-1]['won_flag']]:
                raise ValueError(f'{row["id"]}: unexpected appearing condition {first}')
            first['param'] = [r['phases'][0]['won_flag']]
            seen.add(row['id'])
    if seen != set(by):
        raise ValueError(f'missing Arven rows {set(by) - seen}')
    placement = encode(schema, tree)
    if schema.decode(placement) != tree:
        raise ValueError('placement readback')
    files[za.L['placement'] + '.bin'] = placement
    files.update(messages(keys))
    # readback: our rows lead, the stock/UN/UW rows follow unchanged
    for path, new in ((RESULT, flee), (za.MAP_TRIGGER, talk)):
        back = T.rows(files[path])
        if [x for x in back if x in new] != new or len(back) != len(T.rows(src[path])) + len(new):
            raise ValueError(f'{path} readback')
    return src, files, pins


def stage(group, out):
    if out.exists():
        raise SystemExit(f'{out} exists; pick a new --out')
    src, files, pins = build(group)
    for logical, body in files.items():
        f = out / 'romfs' / logical
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)
    (out / 'pins.json').write_text(json.dumps({'pins': pins}, indent=1), encoding='utf-8')
    manifest = {'kind': 'xd-phase2-standin', 'mounted': False, 'group': group.name,
                'inputs': {p: sha(b) for p, b in src.items()},
                'files': {p: sha(b) for p, b in files.items()}}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    print(f'{out}: {len(files)} romfs files, {len(pins)} pins')


def check(group, out):
    m = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    now = {p: sha(b) for p, b in inputs(group).items()}
    drift = {p: (m['inputs'].get(p), h) for p, h in now.items() if m['inputs'].get(p) != h}
    print('OK: inputs unchanged since build' if not drift else json.dumps(drift, indent=1))
    return 1 if drift else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('stage', 'check'))
    ap.add_argument('--group', type=Path, default=GROUP)
    ap.add_argument('--out', type=Path, default=OUT)
    a = ap.parse_args()
    if a.cmd == 'stage':
        stage(a.group, a.out)
    else:
        sys.exit(check(a.group, a.out))


if __name__ == '__main__':
    main()
