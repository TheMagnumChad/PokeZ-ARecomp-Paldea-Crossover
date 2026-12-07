"""WJ r18: gifts + trades as data, round 2 (stage private/wj-gifts-05 + text stage private/wj-trades-text-01; unmounted).

Changes from wj-gifts-04 (WJ_gifts04.py, reused):
  starters   DROPPED here. The default build's ek5 already gives them by data: Clavell's W25C menu rows run command 10
             pld_ek_start_<choice> (MAPNAME_LUMIOSE) and write WEVT_COMMON_0080_FIRST_POKEMON = 0/1/2 (grass/fire/water).
             A second giver would double-give. Only the VALUES differ (ek5 copies the stock test_encount_init_poke_0
             donor): report 'ek5_starter_diff' lists the Compass values ek5's three rows should take (ek5 owner).
  Munchlax   giver found through SV's own data: main.blua names s1_main_0160_oniballoon_gonbe with
             ONIBALLOON_REWARD_03 / oniballoon_entrynpc_*; su1_world_npc places the entry NPC
             shrine_shop_npc_tr1310_scaryf_NoA1_1 (tr1310_scaryf, popup_s1_oniballoon_entrynpc_01) -> p1_dlc1.
             Gate: WJ_GIFT_S1_MAIN_0160_ONIBALLOON_GONBE_REQ (writer = the Ogre Oustin' first clear: not ported).
  trades     command 10 [row, trader npc id, SV trainerId, pld_trade_nick_<key>, NONE, MALE|FEMALE (SV parentSex 1|2)];
             nickname + OT name labels in Z-A's own nickname bank (common/namelist, stock + appended) and SV's trade
             dialogue (script/field_trade, 239 lines) as bank wjtr, both 11 languages, raw SV lines (DT method).
             Held item: SV 50 = Z-A 50 = Rare Candy (same id, same English name) -> holdItem 50.
             The 3 forms BJ left unmapped (917-1 Dudunsparce three-segment, 194-1 Paldean Wooper, 128-1 Paldean
             Tauros) get rows at the same slot/form; they are marked needs_forms_set (all three are complete in the
             sealed w12-sv-pokemon-03-c candidate: personal, dex, catalogue, icons, model folders).
Usage: WJ_gifts05.py build | check
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_gifts04 as G4  # noqa: E402

PRIVATE = G4.PRIVATE
OUT, TEXT = PRIVATE / 'wj-gifts-05', PRIVATE / 'wj-trades-text-01'
EK5 = Path('D:/Games/Paldea/shared-build/data/mods/ek5/romfs') / G4.PD
SU1_NPC = 'world/scene/parts/field/streaming_event/su1_world_npc_/su1_world_npc_0.trscn'
MUNCHLAX = ('shrine_shop_npc_tr1310_scaryf_NoA1_1', 'tr1310_scaryf-tr1310_00')
STARTERS = {'common_0065_kusa': 'pld_ek_start_kusa', 'common_0065_hono': 'pld_ek_start_hono',
            'common_0065_mizu': 'pld_ek_start_mizu'}
TOWN_TEXT = {'trade_t03_0872': 'a', 'trade_c02_0194': 'b', 'trade_c03_0093': 'c'}   # SV field_trade a/b/c = sub_044 A/B/C
NEEDS_FORMS = {'trade_gest_aoki': (917, 1), 'trade_gest_chiri': (194, 1), 'trade_gest_nemo': (128, 1)}
ITEM_SAME_ID = {50}                                     # verified: SV itemname[50] == Z-A itemname[50] == 'Rare Candy'
BANK = 'wjtr'


def sv_text_labels(key):
    if key in TOWN_TEXT:
        t = TOWN_TEXT[key]
        return f'msg_field_trade_{t}_nickname', f'msg_field_trade_{t}_parent_01'
    k = {'shiano': 'siano'}.get(key.split('_', 2)[2], key.split('_', 2)[2])   # SV's own text label spells 'siano'
    return f'msg_field_nickname_trade_gest_{k}', f'msg_field_parent_trade_gest_{k}'


def za_read(paths):
    from W4V_probe import read
    got = read('za', paths, 64 << 20)
    assert all(got.get(p) for p in paths), [p for p in paths if not got.get(p)]
    return got


def text_files(trades):
    import W17_dex as w
    from W17_msg import Msg, write_dat, write_tbl
    files, missing = {}, []
    for lang, sv in w.SV_LANG.items():
        p = f'message/dat/{sv}/script/field_trade'
        g = G4.violet([p + '.dat', p + '.tbl'])
        src = Msg(g[p + '.dat'], g[p + '.tbl'])
        zp = f'ik_message/dat/{lang}/common/namelist'
        zg = za_read([zp + '.dat', zp + '.tbl'])
        nl = Msg(zg[zp + '.dat'], zg[zp + '.tbl'])
        labels, lines = list(nl.labels), list(nl.lines)
        for t in trades:
            for kind, sv_label in zip(('nick', 'ot'), sv_text_labels(t['key'])):
                line = src.get(sv_label)
                if line is None:
                    missing.append([lang, sv_label])
                    continue
                labels.append(f'pld_trade_{kind}_{t["key"].lower()}')
                lines.append(line)
        rel = f'romfs/ik_message/dat/{lang}/common/namelist'
        files[rel + '.dat'], files[rel + '.tbl'] = write_dat(lines), write_tbl(labels + [nl.max_label])
        back = Msg(files[rel + '.dat'], files[rel + '.tbl'])
        assert back.labels == labels and back.lines == lines, lang
        dl = [f'wjtr_{l.removeprefix("msg_")}' for l in src.labels]
        rel = f'romfs/ik_message/dat/{lang}/script/{BANK}'
        files[rel + '.dat'], files[rel + '.tbl'] = write_dat(list(src.lines)), write_tbl(dl + ['msg_wjtr_max'])
    return files, missing


def build_files():
    files4, _ = G4.build_files()
    doc = json.loads(files4['rows.json'])
    proj = {r['key']: r for r in json.loads(G4.PROJ.read_text(encoding='utf-8'))['acquisitions_and_battles']}
    import BO_check as BO
    import WJ_gifts_data as G
    schema, _, _ = G.stock()
    raw = G4.PD_SRC.read_bytes()
    table = schema.decode(raw, enum_names=False)
    ek5_rows = {r['id']: r for g in table['values'] for r in g['root']}
    mons = {}
    for m in doc['pokemon_data']:
        mons[m['id']] = m
    diff = {}
    for key, ek in STARTERS.items():
        ours = mons.pop(f'wj_addpoke_{key}')
        theirs = ek5_rows[ek]
        diff[ek] = {f: {'ek5': theirs[f], 'compass': ours[f]} for f in ours if f not in ('id',) and ours[f] != theirs[f]}
    trades = [r for r in proj.values() if r['kind'] == 'trade']
    for t in trades:
        rid = f"wj_tradepoke_{t['key'].lower()}"
        sp = t['source_parameters']
        if t['key'] in NEEDS_FORMS:
            mons[rid] = G4.za_row(rid, sp, *NEEDS_FORMS[t['key']])
        if sp.get('item') in ITEM_SAME_ID:
            mons[rid]['holdItem'] = {'holdItem': sp['item']}
    table['values'][G.GROUP]['root'] = table['values'][G.GROUP]['root'] + list(mons.values())
    body = BO.encode(schema, table)
    back = schema.decode(body, enum_names=False)
    assert back == table and back['values'][0] == schema.decode(raw, enum_names=False)['values'][0]

    import W4Town_towns as towns
    from W4_scene_write import parse
    import DT_town_npcs as DT
    raw_npc = G4.violet([SU1_NPC])[SU1_NPC]
    obj = [o for o in parse(raw_npc)['objects'] if o['type'] == 'trinity_ObjectTemplate'
           and towns.root_name(o) == MUNCHLAX[0]]
    assert len(obj) == 1, len(obj)
    h, = DT.humans(obj[0])
    givers = {k: v for k, v in doc['givers'].items() if k != 'clavell'}
    givers['oniballoon_entry'] = {'id': 'npc_wj_gift_oniballoon_entry', 'spawner': 'spawner_wj_gift_oniballoo',
                                  'area': 'p1_dlc1', 'pack': MUNCHLAX[1], 'sv_scene': SU1_NPC, 'sv_object': MUNCHLAX[0],
                                  'gifts': ['s1_main_0160_oniballoon_gonbe'], **G4.pose(h)}
    rows = []
    for r in doc['rows']:
        if r['key'] in STARTERS:
            continue
        r = dict(r)
        if r['key'] == 's1_main_0160_oniballoon_gonbe':
            r['npc'], r['open'] = 'npc_wj_gift_oniballoon_entry', 'REQ writer = Ogre Oustin\u2019 first clear (minigame not ported)'
            req = 'WJ_GIFT_S1_MAIN_0160_ONIBALLOON_GONBE_REQ'
            r['branches'][0]['conds'][0].insert(0, {'name': 'flag_condition', 'op': 1, 'params': [req]})
        if r['key'].startswith('trade_'):
            sp = proj[r['key']]['source_parameters']
            sex = {1: 'MALE', 2: 'FEMALE'}[sp['parentSex']]
            cmd = r['branches'][0]['cmds'][0][0]
            cmd['params'] = [cmd['params'][0], r['npc'], str(sp['trainerId']), f"pld_trade_nick_{r['key'].lower()}",
                             'NONE', sex]
            r['ot_name_label'] = f"pld_trade_ot_{r['key'].lower()}"
        rows.append(r)
    for key, (dev, form) in NEEDS_FORMS.items():
        sp = proj[key]['source_parameters']
        flag = f'WJ_TRADE_{key.upper()}_GOT'
        rows.append({'key': key, 'kind': 1, 'npc': f"npc_wj_guest_{key.split('_', 2)[2].lower()}", 'flag': flag,
                     'needs_forms_set': 'w12-sv-pokemon-03-c', 'ot_name_label': f'pld_trade_ot_{key.lower()}',
                     'branches': [{'conds': [[G4.flag_off(flag)]], 'cmds': [[
                         {'code': 10, 'params': [f'wj_tradepoke_{key.lower()}', f"npc_wj_guest_{key.split('_', 2)[2].lower()}",
                                                 str(sp['trainerId']), f'pld_trade_nick_{key.lower()}', 'NONE',
                                                 {1: 'MALE', 2: 'FEMALE'}[sp['parentSex']]]},
                         {'code': 8, 'params': [flag, 'TRUE']}]]}]})
    text, missing = text_files(trades)
    out = {**doc, 'about': __doc__.strip().splitlines()[0], 'givers': givers, 'rows': rows,
           'pokemon_data': list(mons.values()), 'ek5_starter_diff': diff, 'text_missing': missing,
           'open': [o for o in doc['open'] if 'item' not in o['open'] and 'no Z-A slot' not in o['open']]}
    files = {f'romfs/{G4.PD}': body, 'rows.json': json.dumps(out, ensure_ascii=False, indent=1).encode('utf-8')}
    info = {'gift_rows': sum(not r['key'].startswith('trade_') for r in rows),
            'trade_rows': sum(r['key'].startswith('trade_') for r in rows), 'pokemon_data_rows': len(mons),
            'text_missing': len(missing)}
    return files, text, info


def write(root, files):
    for rel, body in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(body)
    (root / 'manifest.json').write_text(json.dumps({'layer': root.name, 'mounted': False,
                                                    'files': {r: sha256(b).hexdigest() for r, b in files.items()}},
                                                   indent=1), encoding='utf-8')


def check():
    files, text, info = build_files()
    for root, fs in ((OUT, files), (TEXT, text)):
        m = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
        assert m['files'] == {r: sha256(b).hexdigest() for r, b in fs.items()}, root.name
        assert all(sha256((root / r).read_bytes()).hexdigest() == h for r, h in m['files'].items()), root.name
    return {'ok': True, **info}


if __name__ == '__main__':
    if (sys.argv[1] if len(sys.argv) > 1 else 'check') == 'build':
        f, t, _ = build_files()
        write(OUT, f)
        write(TEXT, t)
    print(json.dumps(check()))
