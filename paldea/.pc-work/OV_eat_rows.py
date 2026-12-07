"""OV: kind-10 rows for the 20 SV restaurant dishes (HM/HC results 27200+10*r+k, r over HC RESTAURANTS 02,03,08,09).

Each row [PokemonCenterEvent, <result>] (1) debits the Compass dish price with command 58 and a NEGATIVE amount, (2) writes
the meal index m = 5*r + k as five system flags FEVT_OV_EAT_B0..B4, (3) flips the strobe FEVT_OV_EAT_GO (two branches:
GO set -> clear it, otherwise set it). OV_eat.c (mh-36 ov-eat) sees GO change and calls qa_mp_activate(m).

  TR-OV-1 (open): no proven money debit and no proven money check exist in the project (command 58 is only proven as a grant,
  W25A_auction.py:40; W25b fixture adds p[0]). A negative amount is the SV AddMoney(0, -price) shape and is UNPROVEN, and
  there is no affordability condition: an unaffordable dish may drive the wallet down or clamp it. `--charge none` stages the
  rows without the debit (safe fallback; the Meal Power still applies). The first native spec (OV_ov-eat-a01) therefore
  measures the wallet from the private save before/after and the lead picks `cmd58` or `none` for a release.

  python -B OV_eat_rows.py selftest   simulate all 20 rows twice (no game data needed when the shops-02 manifest is absent)
  python -B OV_eat_rows.py stage [--charge cmd58|none]
                                      write D:/.../chatgpt/HC/ov-eat-01 = shops-02 trigger_map_t2.bin + the 20 rows
Static only: no compiler, host build, game or lock. The stage never touches shops-02 (sealed) or system_flag.
OV_w7_table.py appends the six flag names to the production system_flag.bin in w7-ov-eat-01.
"""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

HOST = 'PokemonCenterEvent'
RESTAURANTS = ('02', '03', '08', '09')
RESULT_BASE = 27200
BIT_FLAGS = tuple(f'FEVT_OV_EAT_B{i}' for i in range(5))
GO_FLAG = 'FEVT_OV_EAT_GO'
FLAG_NAMES = BIT_FLAGS + (GO_FLAG,)
CHARGES = ('cmd58', 'none')
STAGE_NAME = 'ov-eat-01'
HC_ROOT = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/HC')
SHOPS = HC_ROOT / 'shops-02'
MAP_TRIGGER = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
FORCE = {'name': 'force_condition', 'op': None, 'params': None}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def result_code(r, k):
    return RESULT_BASE + 10 * r + k


def flag_on(name):
    return [{'name': 'flag_condition', 'op': 1, 'params': [name]}]


def set_flag(name, value):
    return {'code': 8, 'params': [name, 'TRUE' if value else 'FALSE']}


def row(result, meal, price, charge):
    require(0 <= meal < 20 and charge in CHARGES and price > 0, f'bad row {result} {meal} {price} {charge}')
    pay = [{'code': 58, 'params': [str(-price)]}] if charge == 'cmd58' else []
    bits = [set_flag(f, bool(meal >> i & 1)) for i, f in enumerate(BIT_FLAGS)]
    return {'kind': 10, 'params': [HOST, str(result)], 'branches': [
        {'conds': [flag_on(GO_FLAG)], 'cmds': [[*pay, *bits, set_flag(GO_FLAG, False)]]},
        {'conds': [[FORCE]], 'cmds': [[*pay, *bits, set_flag(GO_FLAG, True)]]}]}


def rows(prices, charge='cmd58'):
    """prices: {restaurant: [five dish prices]}. Returns the 20 kind-10 rows in meal-index order."""
    require(tuple(prices) == RESTAURANTS and all(len(v) == 5 for v in prices.values()), 'restaurant order or dish count')
    return [row(result_code(r, k), 5 * r + k, int(prices[n][k]), charge)
            for r, n in enumerate(RESTAURANTS) for k in range(5)]


# ------------------------------------------------------------------------------------------------ simulation
def simulate(table, result, flags, money):
    """First-match branch semantics (as the talk dispatcher and W25b_fixture). Returns the new money."""
    hits = [r for r in table if r['params'] == [HOST, str(result)]]
    require(len(hits) == 1, f'result {result}: {len(hits)} rows')
    for br in hits[0]['branches']:
        if all(any(c['name'] == 'force_condition' or
                   (c['name'] == 'flag_condition' and (c['params'][0] in flags) == (c['op'] == 1)) for c in g)
               for g in br['conds']):
            for c in br['cmds'][0]:
                if c['code'] == 8:
                    (flags.add if c['params'][1] == 'TRUE' else flags.discard)(c['params'][0])
                elif c['code'] == 58:
                    money += int(c['params'][0])
            return money
    raise AssertionError(f'result {result}: no branch matched')


def selftest(prices=None, charge='cmd58'):
    prices = prices or {n: [1000 + 100 * i + 10 * k for k in range(5)] for i, n in enumerate(RESTAURANTS)}
    table = rows(prices, charge)
    require(len(table) == 20 and len({r['params'][1] for r in table}) == 20, '20 distinct results')
    seen = set()
    flags, money = set(), 100000
    for rep in range(2):                     # twice: the strobe must change both times
        for r, n in enumerate(RESTAURANTS):
            for k in range(5):
                before_go = GO_FLAG in flags
                before = money
                money = simulate(table, result_code(r, k), flags, money)
                meal = sum(1 << i for i, f in enumerate(BIT_FLAGS) if f in flags)
                require(meal == 5 * r + k, f'result {result_code(r, k)} wrote meal {meal}')
                require((GO_FLAG in flags) != before_go, 'GO must change on every eat')
                require(before - money == (int(prices[n][k]) if charge == 'cmd58' else 0), 'debit differs from the price')
                seen.add(meal)
    require(seen == set(range(20)), 'all 20 meals reachable')
    for r in table:                          # shape checks the trigger encoder relies on
        require(r['kind'] == 10 and r['params'][0] == HOST and len(r['branches']) == 2, 'row shape')
    return {'rows': len(table), 'charge': charge, 'flags': list(FLAG_NAMES)}


def selftest_refusals():
    base = {n: [1000] * 5 for n in RESTAURANTS}
    refused = 0
    for bad in ({n: [1000] * 4 for n in RESTAURANTS}, {'09': [1000] * 5, '08': [1000] * 5, '03': [1000] * 5, '02': [1000] * 5},
                {**base, '02': [0, 1, 1, 1, 1]}):
        try:
            rows(bad)
        except (ValueError, KeyError):
            refused += 1
            continue
        raise AssertionError('accepted an invalid price table')
    try:
        row(27200, 20, 100, 'cmd58')
    except ValueError:
        refused += 1
    else:
        raise AssertionError('accepted meal index 20')
    return refused


# ------------------------------------------------------------------------------------------------ stage
def shop_manifest():
    return json.loads((SHOPS / 'manifest.json').read_bytes().decode('utf-8-sig'))


def dish_prices(manifest):
    out = {}
    for n in RESTAURANTS:
        dishes = manifest['dishes'][n]
        require([d['result'] for d in dishes] == [result_code(RESTAURANTS.index(n), k) for k in range(5)],
                f'restaurant {n}: shops-02 result codes changed')
        out[n] = [d['price'] for d in dishes]
    return out


def stage(charge='cmd58'):
    from hashlib import sha256
    import W6C_build as w6

    out = HC_ROOT / STAGE_NAME
    require(not out.exists(), f'OV stage exists and is sealed: {out}')
    manifest = shop_manifest()
    prices = dish_prices(manifest)
    table = rows(prices, charge)
    selftest(prices, charge)
    base = (SHOPS / 'romfs' / MAP_TRIGGER).read_bytes()
    require(sha256(base).hexdigest() == manifest['replaced'][MAP_TRIGGER], 'shops-02 trigger table changed')
    require(not any(r['kind'] == 10 and r['params'][0] == HOST and r['params'][1] in {t['params'][1] for t in table}
                    for r in w6.T.rows(base)), 'shops-02 already carries a dish row')
    body = w6.T.append(base, table)
    pending = HC_ROOT / (STAGE_NAME + '.pending')
    dst = pending / 'romfs' / MAP_TRIGGER
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(body)
    info = dict(kind='ov-eat-rows', native_verified=False, base_stage='shops-02', base_trigger_sha256=sha256(base).hexdigest(),
                trigger_sha256=sha256(body).hexdigest(), charge=charge, debit_proven=False, rows=len(table),
                results=[r['params'][1] for r in table], flags=list(FLAG_NAMES), w7_rows_needed=len(FLAG_NAMES),
                replaced={MAP_TRIGGER: sha256(body).hexdigest()})
    (pending / 'manifest.json').write_text(json.dumps(info, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    pending.rename(out)
    return info


if __name__ == '__main__':
    args = sys.argv[1:]
    charge = args[args.index('--charge') + 1] if '--charge' in args else 'cmd58'
    require(args[:1] in (['selftest'], ['stage']) and charge in CHARGES, 'usage: OV_eat_rows.py selftest|stage [--charge cmd58|none]')
    if args[0] == 'selftest':
        prices = dish_prices(shop_manifest()) if (SHOPS / 'manifest.json').is_file() else None
        result = {c: selftest(prices, c) for c in CHARGES}
        result['refusals'] = selftest_refusals()
        result['real_prices'] = prices is not None
        print(json.dumps(result))
    else:
        print(json.dumps(stage(charge)))
