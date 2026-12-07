"""NE (2026-12-01): bag-edited PRIVATE QA save seeds for the recipe-picker plans (NB nb-pk-*), replacing the proposed
LARECOMP_IF_QA_BAG env (it never existed in any module).

Source: the HJ picnic QA seed `mh-smk-play-09` (a run output of our own QA chain; never the user's supplied save).
Each seed is a copy of its save_0/main with only bag records rewritten (block 0x21C9BD44, 3008 records of 16 bytes:
i32 pocket, u32 quantity, u32 word, u32 word; AS_run_w18_mega/BI_items layout). An added ingredient copies the
trailing words of the pocket-3 donor record (Tiny Mushroom 86: {3, n, 8, 0}; IF_recipe_picker.DONOR, the pocket of
every IF/W19 ingredient row). Edits are XOR spans inside the record payload (the stream cipher is positional), then
the trailing 32-byte authentication is recomputed with the launcher's own `save_context()` authenticator; a readback
re-parses the bag and checks that nothing outside the spans changed.

Seeds (QA/<seed>/save/save_0/{main,backup} + receipt.json, receipt shaped like other seeds plus a `bag` block):
  ne-pk-bag-all-01   Peanut Butter + Marmalade sets + item 1845 x1 (a short set: lists nothing)  (nb-pk-unlock)
  ne-pk-bag-pm-01    Peanut Butter + Marmalade sets                                      (nb-pk-flow)
  ne-pk-bag-pb-01    Peanut Butter set only                                              (nb-pk-save)
Recipes come from the private IF table (IF/picker-02/host/recipes.json, symbol -> ingredients); nothing from it is
written to the workspace except item ids and counts.

Usage: NE_seed.py check | stage      (check = build in memory, verify, write nothing; stage = write new seeds only,
refuses an existing seed dir). No compiler, no game, no lock.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import za_native_hotel_save_location_token as records  # noqa: E402
from za_academy_area_registry import QA, save_context  # noqa: E402

SOURCE_SEED = 'mh-smk-play-09'
SOURCE = QA / SOURCE_SEED
RECIPES = QA.parent / 'IF/picker-02/host/recipes.json'
BAG_KEY, BAG_WIDTH, RECORD, RECORDS = 0x21C9BD44, 48128, 16, 3008
DONOR, POCKET = 86, 3
SEEDS = {'ne-pk-bag-all-01': {'PEANUT_BUTTER': 1, 'MARMALADE': 1},
         'ne-pk-bag-pm-01': {'PEANUT_BUTTER': 1, 'MARMALADE': 1},
         'ne-pk-bag-pb-01': {'PEANUT_BUTTER': 1}}
EXTRA = {'ne-pk-bag-all-01': {1845: 1}}   # NB BAG_ALL's short item: must not complete any recipe
# The start set (SV's 5 starting grants) must stay unmakeable in every seed except where named above, so nb-pk-start
# keeps the source seed (empty ingredient bag).
START = ('HAM_BUTTER', 'JAM', 'PICKLE', 'HAM', 'CHEESE')


def require(ok, message):
    if not ok:
        raise SystemExit(f'NE_seed: {message}')


def bag_header(raw, contract):
    limit = records.MAX_SMALL_BYTES
    try:
        records.MAX_SMALL_BYTES = BAG_WIDTH
        _, headers = records.headers(raw, contract)
    finally:
        records.MAX_SMALL_BYTES = limit
    header = headers[BAG_KEY]
    require((header.kind, header.width) == (4, BAG_WIDTH), 'bag framing changed')
    return header


def bag(raw, contract):
    return records.small_payload(raw, BAG_KEY, bag_header(raw, contract), contract[0])


def recipe_rows():
    rows = {r['symbol']: r for r in json.loads(RECIPES.read_text(encoding='utf-8'))}
    require(len(rows) == 151, 'IF recipe table must hold 151 rows')
    return rows


def wanted(rows, recipes):
    """{za_item: count} needed for `recipes` (counts add up across recipes)."""
    out = {}
    for symbol, times in recipes.items():
        for i in rows[symbol]['ingredients']:
            out[i['za_item']] = out.get(i['za_item'], 0) + i['count'] * times
    return out


def payload_offset(raw, contract):
    """Absolute file offset of the bag payload's first byte (SmallRecord.offset is the payload start, as in
    AS_run_w18_mega's party span)."""
    return bag_header(raw, contract).offset


def build(source, contract, authenticate, items):
    stock = bag(source, contract)
    donor = stock[DONOR * RECORD:DONOR * RECORD + RECORD]
    require(struct.unpack_from('<iI', donor)[0] == POCKET, 'donor record is not pocket 3')
    start = payload_offset(source, contract)
    body = bytearray(source[:-32])
    spans = []
    for item, count in sorted(items.items()):
        require(0 < item < RECORDS and 0 < count <= 999, f'bad item {item}x{count}')
        before = stock[item * RECORD:item * RECORD + RECORD]
        pocket, have = struct.unpack_from('<iI', before)
        require(pocket in (-1, POCKET), f'item {item} sits in pocket {pocket}')
        after = struct.pack('<iI', POCKET, have + count if pocket == POCKET else count) + donor[8:]
        offset = start + item * RECORD
        body[offset:offset + RECORD] = bytes(a ^ b ^ c for a, b, c in zip(source[offset:offset + RECORD], before, after))
        spans.append((offset, before, after))
    result = bytes(body) + authenticate(bytes(body))
    require(authenticate(result[:-32]) == result[-32:] and len(result) == len(source), 'authentication failed')
    edited = bag(result, contract)
    for offset, before, after in spans:
        at = offset - start
        require(edited[at:at + RECORD] == after, 'bag readback differs')
    end = 0
    for offset, before, _ in spans:
        require(source[end:offset] == result[end:offset], 'change outside the bag spans')
        end = offset + RECORD
    require(source[end:-32] == result[end:-32], 'change outside the bag spans')
    return result, edited


def makeable(rows, edited):
    have = {i: struct.unpack_from('<iI', edited, i * RECORD) for i in range(RECORDS)}
    return sorted(s for s, r in rows.items()
                  if all(have[i['za_item']][0] == POCKET and have[i['za_item']][1] >= i['count'] for i in r['ingredients']))


def main(argv):
    mode = argv[1] if len(argv) > 1 else 'check'
    require(mode in ('check', 'stage'), 'usage: NE_seed.py check|stage')
    _, _, contract, authenticate = save_context()
    main_path = SOURCE / 'save/save_0/main'
    source = main_path.read_bytes()
    source_receipt = json.loads((SOURCE / 'receipt.json').read_text(encoding='utf-8'))
    require(source_receipt.get('exit_code') == 0 and authenticate(source[:-32]) == source[-32:], 'source seed invalid')
    rows = recipe_rows()
    require(not makeable(rows, bag(source, contract)), 'source seed already makes a recipe')
    report = {}
    for seed, recipes in SEEDS.items():
        items = {**wanted(rows, recipes), **EXTRA.get(seed, {})}
        result, edited = build(source, contract, authenticate, items)
        can = makeable(rows, edited)
        require(set(can) == set(recipes), f'{seed}: makeable {can} != target {sorted(recipes)}')
        report[seed] = {'sha256': sha256(result).hexdigest(), 'makeable': can}
        if mode == 'stage':
            out = QA / seed
            require(not out.exists(), f'{seed} already exists; new seed names only')
            (out / 'save/save_0').mkdir(parents=True)
            for name in ('main', 'backup'):
                (out / 'save/save_0' / name).write_bytes(result)
            receipt = {'exit_code': 0, 'seeded_qa_save': True, 'fresh_private_save': True,
                       'source_seed': SOURCE_SEED, 'source_main_sha256': sha256(source).hexdigest(),
                       'main_sha256': report[seed]['sha256'], 'supplied_save': False,
                       'bag': {'block': hex(BAG_KEY), 'pocket': POCKET, 'donor_record': DONOR,
                               'items': {str(k): v for k, v in sorted(items.items())}, 'recipes': recipes,
                               'makeable': can},
                       'note': 'NE_seed.py: copy of a QA seed with bag records rewritten (XOR spans, launcher '
                               'authenticator); for NB nb-pk plans; private, never packaged'}
            (out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
            require((out / 'save/save_0/main').read_bytes() == result, 'write readback failed')
    print(json.dumps({'mode': mode, 'source': SOURCE_SEED, 'seeds': {k: v['makeable'] for k, v in report.items()}}))


if __name__ == '__main__':
    main(sys.argv)
