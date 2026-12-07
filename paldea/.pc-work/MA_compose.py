"""MA: composed table layer compose-01 for the release layer overlaps HM/IJ, HM/JY, IJ/JY and KB-02/HM.

Four layers (HM shops-02, IJ tm-03, KB raid-fidelity-02, the JY story stages) each ship a WHOLE copy of the same four
or five tables built from stock, so any two of them replace each other's rows. All four copies are stock + appended
rows (checked), so the row-level union is exact:

  trigger_map_t2.bin      stock + the added rows of HM, IJ, KB-02 and JY ek6/gd1/gf1/gg1 (deduplicated, key clash = error)
  npc_talk_data.bin       stock + the added rows of HM and the four JY stages
  event_ik.blua           every layer patches only proto 0.6340 and refuses a second patch, so it is regenerated once:
                          CH-patched stock -> HC event_block(HM buys + IJ buys, HM says) -> W25C patch(HM + JY menus).
                          Each layer's event is first rebuilt from its own inputs and compared byte for byte.
  shop_item / lineup      HM shops-02 tables + IJ's nine TM-store lineups. IJ's event keys carry no badge count, but the
                          merged event counts badges like HM's, so each IJ lineup is listed for all 9 counts (identical).
  sidecar/shop_prices     HM shops + the IJ store prices under the nine count ids; price table compiled to ma/price-01.

Output (private, never packaged): private/ma/compose-01 and private/ma/price-01. Sealed layers are not touched. The
manifest names, per layer, the members the composed layer replaces (`replaces`); a mount must drop those from the layers.

  python -B MA_compose.py dry       build in memory and run every check, write nothing
  python -B MA_compose.py stage     build and write (refuses existing outputs)
  python -B MA_compose.py check     rebuild and compare every byte, rerun the controlled event cases

Static only: no game, no lock, no compiler. Controlled fixtures, not live gameplay.
"""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

os.environ.setdefault('BX_SV_FIXTURE', '1')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'ma/compose-01'
PRICE_OUT = PRIVATE / 'ma/price-01'
HM = PRIVATE / 'chatgpt/HC/shops-02'
IJ03 = PRIVATE / 'chatgpt/IJ/tm-03'
# IJ tm-04 only repositions mainland pickups (NPC tables and point scenes); the tables read here are the tm-03 bytes.
IJ = PRIVATE / 'chatgpt/IJ/tm-04' if (PRIVATE / 'chatgpt/IJ/tm-04/manifest.json').is_file() else IJ03
KB2 = PRIVATE / 'chatgpt/JW/raid-fidelity-02/mods/cv-raid/romfs'
JY = {'ek6-tf21': 'ek5', 'gd1-tf21': 'jygd', 'gf1-tf21': 'jygf', 'gg1-tf21': 'jygg'}
DESK = dict(prompt='msg_pld_jygg_jy_desk_prompt', options=['msg_pld_jygg_jy_desk_yes', 'msg_pld_jygg_jy_desk_no'],
            bank='pld_jygg', speaker=None, base=28700, cancel=False)
COUNTS = range(9)

TRIG = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
TALK = 'ik_event/bin/npc_talk_data/npc_talk_data.bin'
EVENT = 'script/lua/bin/release/event_ik/event_ik.blua'
SHOP = 'world/exl/shop/shop/shop_item.bin'
LINEUP = 'world/exl/shop/shop_item_lineup/shop_item_lineup.bin'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')


def jy_root(stage):
    return PRIVATE / 'jy' / stage / 'overlay/mods' / JY[stage] / 'romfs'


def ij_same_tables():
    """The IJ members this layer reads must be identical in every IJ revision that exists."""
    for member in (TRIG, EVENT, SHOP, LINEUP, 'sidecar/shop_prices.json'):
        rel = member if member.startswith('sidecar') else 'romfs/' + member
        require((IJ / rel).read_bytes() == (IJ03 / rel).read_bytes(), f'IJ {IJ.name} changed {member}')


def sources():
    """(label, romfs root) in composition order."""
    return [('hm-shops', HM / 'romfs'), ('ij-tms', IJ / 'romfs'), ('kb-raid-02', KB2),
            *[(f'jy-story:{s}', jy_root(s)) for s in JY]]


# ---------------------------------------------------------------------------------------------------- tables
def stock_tables():
    import W6C_build as w6
    return w6._za(w6.MAP_TRIGGER), w6._za(w6.NPC_TALK)


def trigger_union(stock):
    import W6C_trigger as T
    srows = T.rows(stock)
    sk = [json.dumps(r, sort_keys=True) for r in srows]
    seen, rows, counts = {}, [], {}
    for label, root in sources():
        path = root / TRIG
        if not path.is_file():
            continue
        data = path.read_bytes()
        require(stock in data, f'{label}: trigger table does not carry the stock block')
        got = T.rows(data)
        require([json.dumps(r, sort_keys=True) for r in got[:len(srows)]] == sk, f'{label}: stock rows changed')
        added = got[len(srows):]
        counts[label] = len(added)
        for r in added:
            key, body = (r['kind'], tuple(r['params'] or ())), json.dumps(r, sort_keys=True)
            if key in seen:
                require(seen[key][1] == body, f'trigger row {key}: {seen[key][0]} and {label} differ')
                continue
            seen[key] = (label, body)
            rows.append(r)
    return T.append(stock, rows), dict(rows_added=len(rows), per_layer=counts)


def talk_union(stock):
    import W6C_flat as FL
    from W9_flat import Buf

    def keys(data):
        buf = Buf(data)
        return [buf.string(buf.table(at).field_at(0)) for at in FL._rows(data)]

    skeys = keys(stock)
    seen, trees, counts = {}, [], {}
    for label, root in sources():
        path = root / TALK
        if not path.is_file():
            continue
        data = path.read_bytes()
        require(stock in data, f'{label}: talk table does not carry the stock block')
        got = keys(data)
        require(got[:len(skeys)] == skeys, f'{label}: stock talk rows changed')
        counts[label] = len(got) - len(skeys)
        for i in range(len(skeys), len(got)):
            tree = FL.row_tree(data, i)
            if got[i] in seen:
                require(seen[got[i]] == tree, f'talk row {got[i]}: layers differ')
                continue
            seen[got[i]] = tree
            trees.append(tree)
    return FL.append(stock, trees), dict(rows_added=len(trees), per_layer=counts)


# ------------------------------------------------------------------------------------------------------ event
def store_points():
    """IJ's stores in STORE_TOWNS order (its manifest is written key-sorted; event bytecode depends on the order)."""
    import IJ_tms as ij
    stores = json.loads((IJ / 'manifest.json').read_bytes())['stores']
    require(set(stores) == set(ij.STORE_TOWNS), 'IJ store towns changed')
    return {town: stores[town] for town in ij.STORE_TOWNS}


def ij_buys():
    return {s['event']: (s['shop'][:-1], [], 'hc_unused') for s in store_points().values()}


def menus_all():
    import HC_shop_menus as hc
    hm = json.loads((HM / 'manifest.json').read_bytes())
    # HM's manifest is key-sorted; restore the generator's order (event bytecode depends on it)
    hm['buys'] = {v[0]: hm['buys'][v[0]] for v in hc.BUY.values() if v[0] in hm['buys']}
    hm['says'] = {event: hm['says'][event] for event, _ in hc.SAY.values() if event in hm['says']}
    hm['menus'] = {name: hm['menus'][name] for name in hc.menus()}
    ek = json.loads((PRIVATE / 'jy/ek6-tf21/overlay/overlay-manifest.json').read_bytes())['menus']
    out = {**hm['menus'], **ek, 'W25C_jy_desk': DESK}
    require(len(out) == len(hm['menus']) + len(ek) + 1, 'menu name collision')
    bases = [m['base'] for m in out.values()]
    require(len(set(bases)) == len(bases), 'two menus share a result base')
    return hm, ek, out


def regenerate(check_parts=True):
    import CH_native as ch
    import DD_progress_flags as dd
    import HC_shop_menus as hc
    import W25C_menu as menu
    from W9_archive import IMAGES

    hm, ek, menus = menus_all()
    base = ch.za_members(IMAGES['za'])[ch.EVENT]
    patched = ch.event_code(base, True)
    hm_buys = {k: tuple(v) for k, v in hm['buys'].items()}
    if check_parts:
        mine = menu.patch(hc.event_block(patched, hm_buys, hm['says']), hm['menus'])
        require(mine == (HM / 'romfs' / EVENT).read_bytes(), 'HM event does not rebuild from its manifest')
        saved, dd.BADGES = dd.BADGES, ()
        try:
            require(hc.event_block(base, ij_buys(), {}) == (IJ / 'romfs' / EVENT).read_bytes(),
                    'IJ event does not rebuild from its stores')
        finally:
            dd.BADGES = saved
        stock = menu.read_stock()
        require(menu.patch(stock, ek) == (jy_root('ek6-tf21') / EVENT).read_bytes(), 'JY ek6 event does not rebuild')
        require(menu.patch(stock, {'W25C_jy_desk': DESK}) == (jy_root('gg1-tf21') / EVENT).read_bytes(),
                'JY gg1 event does not rebuild')
    buys = {**hm_buys, **ij_buys()}
    require(len(buys) == len(hm_buys) + 9, 'buy event collision')
    event = menu.patch(hc.event_block(patched, buys, hm['says']), menus)
    return event, hm, menus, buys


def verify_event(event, hm, menus, buys):
    import CH_native as ch
    import HC_shop_menus as hc
    import W25C_menu as menu
    from HM_shops2 import verify_event as hm_cases

    require(menu.check(event, menus)['keys'] == len(menus), 'a menu failed its decode')
    cases = hm_cases(event, dict(buys={k: list(v) for k, v in hm['buys'].items()}, says=hm['says'], menus=hm['menus']))
    for name, (prefix, _, _) in ij_buys().items():
        for badges in COUNTS:
            calls, _ = hc.simulate(event, name, badges)
            require(calls == [('close',), ('buy', prefix + str(badges))], f'{name} at {badges}: {calls}')
            cases += 1
    for name, m in menus.items():
        if name in hm['menus'] or any(k.startswith('prebattle') for k in m):
            continue          # the HC simulator has no double for the stock pre-battle call; menu.check decoded it above
        for pick in range(len(m['options'])):
            calls, result = hc.simulate(event, name, pick=pick)
            require(result == m['base'] + pick and 'buy' not in [c[0] for c in calls], f'{name} pick {pick}')
            cases += 1
    require(hc.simulate(event, '10') == ([('stock',)], None), 'stock argument no longer reaches the stock code')
    return cases + 1


# ------------------------------------------------------------------------------------------------------ shops
def shops():
    import CH_native as ch
    import HC_shop_menus as hc

    ij_rows = {n: [(i, o) for i, o, _ in rows] for n, rows in ch.lineup_rows((IJ / 'romfs' / LINEUP).read_bytes())}
    lineups = {}
    for town, s in sorted(store_points().items()):
        rows = ij_rows[s['shop'] + '_lineup']
        require(rows, f'{town}: IJ lineup is empty')
        for n in COUNTS:
            lineups[s['shop'][:-1] + str(n)] = rows
    hm_shop, hm_lineup = (HM / 'romfs' / SHOP).read_bytes(), (HM / 'romfs' / LINEUP).read_bytes()
    clash = {n[:-len('_lineup')] for n, _ in ch.lineup_rows(hm_lineup)} & set(lineups)
    require(not clash, f'IJ shop ids already in HM: {sorted(clash)[:3]}')
    shop, lineup = hc.add_shops(hm_shop, hm_lineup, lineups)
    return {SHOP: shop, LINEUP: lineup}, lineups


def prices(lineups):
    hm = json.loads((HM / 'sidecar/shop_prices.json').read_bytes())
    ij = json.loads((IJ / 'sidecar/shop_prices.json').read_bytes())
    out = dict(hm['shops'])
    for town, s in sorted(store_points().items()):
        table = ij['shops'][s['shop']]
        require({int(k) for k in table} == {i for i, _ in lineups[s['shop']]}, f'{town}: price list != lineup')
        for n in COUNTS:
            out[s['shop'][:-1] + str(n)] = table
    differs = dict(hm['differs_from_za'])
    for item, pair in ij['differs_from_za'].items():
        require(differs.setdefault(item, pair) == pair, f'item {item}: HM and IJ price it differently')
    return dict(applied=False, format=hm['format'], shops=out, differs_from_za=differs)


# ----------------------------------------------------------------------------------------------------- driver
def build():
    ij_same_tables()
    stock_trig, stock_talk = stock_tables()
    trig, trig_facts = trigger_union(stock_trig)
    talk, talk_facts = talk_union(stock_talk)
    event, hm, menus, buys = regenerate()
    cases = verify_event(event, hm, menus, buys)
    shop_files, lineups = shops()
    sidecar = encode(prices(lineups))
    files = {'romfs/' + TRIG: trig, 'romfs/' + TALK: talk, 'romfs/' + EVENT: event,
             'romfs/' + SHOP: shop_files[SHOP], 'romfs/' + LINEUP: shop_files[LINEUP],
             'sidecar/shop_prices.json': sidecar}
    replaces = {
        'hm-shops': [TRIG, TALK, EVENT, SHOP, LINEUP],
        'ij-tms': [TRIG, EVENT, SHOP, LINEUP],
        'kb-raid-02': [TRIG],
        **{f'jy-story:{s}': [m for m in (TRIG, TALK, EVENT) if (jy_root(s) / m).is_file()] for s in JY}}
    manifest = dict(
        kind='ma-compose', revision='compose-01', native_verified=False, private=True, packaged=False,
        inputs={label: {m: digest((root / m).read_bytes()) for m in (TRIG, TALK, EVENT, SHOP, LINEUP)
                        if (root / m).is_file()} for label, root in sources()},
        stock={TRIG: digest(stock_trig), TALK: digest(stock_talk)},
        trigger=trig_facts, talk=talk_facts, event_cases=cases, menus=sorted(menus), buys=sorted(buys),
        ij_lineups=len(lineups), count_replication=len(COUNTS), replaces=replaces,
        files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in sorted(files.items())})
    files['manifest.json'] = encode(manifest)
    return files, manifest


def stage():
    require(not OUT.exists() and not PRICE_OUT.exists(), 'compose-01 / price-01 exist; layers are never overwritten')
    files, manifest = build()
    for rel, raw in files.items():
        dest = OUT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    import HU_shop_price_build as hu
    info = hu.compile_tables([OUT / 'sidecar/shop_prices.json'], PRICE_OUT)
    print(json.dumps(summary(manifest, info)))


def dry():
    files, manifest = build()
    print(json.dumps(dict(summary(manifest, dict(shops=0, rows=0)), bytes=sum(map(len, files.values())))))


def check():
    files, manifest = build()
    present = {p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
    require(present == set(files), 'staged file list differs from the rebuild')
    for rel, raw in files.items():
        require((OUT / rel).read_bytes() == raw, f'staged bytes differ from the rebuild: {rel}')
    import HU_shop_price_build as hu
    side = json.loads((OUT / 'sidecar/shop_prices.json').read_bytes())['shops']
    require((PRICE_OUT / 'shop_prices.bin').read_bytes() == hu.make_table(side), 'price table differs')
    print(json.dumps(summary(manifest, json.loads((PRICE_OUT / 'manifest.json').read_bytes()))))


def summary(manifest, price):
    return dict(trigger=manifest['trigger'], talk=manifest['talk'], event_cases=manifest['event_cases'],
                menus=len(manifest['menus']), ij_lineups=manifest['ij_lineups'], price_shops=price['shops'],
                price_rows=price['rows'], files=len(manifest['files']))


if __name__ == '__main__':
    require(sys.argv[1:] in (['stage'], ['check'], ['dry']), __doc__)
    {'stage': stage, 'check': check, 'dry': dry}[sys.argv[1]]()
