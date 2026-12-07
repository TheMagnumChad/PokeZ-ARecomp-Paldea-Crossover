"""Project every cached Violet/Compass TrainerData row into a Z-A planning manifest."""

from collections import Counter
from hashlib import sha256
import json
import re

import F_trainer_projection as fields
from O_closed_anchors import PRIVATE, write_private
from W9_flat import Schema
from W9_archive import Game
from sv_source import fixture_or_selected
import violet_compass_trainer_compat as compass

W9 = PRIVATE / 'w9'
STOCK = 'worlddatatrainertrtypetrtype_array.bfbs.trpak/world/data/trainer/trdata/trdata_array'
SOURCE_JSON_SHA = '34b871b48753182ee1aebf54e01bb9f2b9f227d3059e60416695625b2b088aad'
SOURCE_SCHEMA_SHA = '576fb6412fac6716e6f199b86dd507c1657f9aff65324d5911f505505f7a0d75'


def category(trid):
    group = trid.casefold().split('_', 1)[0]
    roles = {'rival': 'Nemona candidate', 'pepper': 'Arven candidate', 'botan': 'Penny candidate',
             'gym': 'gym or test', 'dan': 'Team Star', 'e4': 'League candidate',
             'su1': 'Kitakami candidate', 'su2': 'Blueberry candidate', 'raid': 'raid-associated'}
    if re.fullmatch(r'area\d+', group):
        return 'route'
    return roles.get(group, 'other or unjoined')


def enums(source, name):
    body, = re.findall(r'^enum (?:\w+\.)*' + name + r' \{([^}]+)\}', source, re.M)
    return {key: int(value) for key, value in re.findall(r'(\w+)=(-?\d+)', body)}


def mapped_row(row, seq, source, target, supported, item_symbols, species_symbols):
    subtype = row['battleType']
    known = target['trainer.TrdataMain']
    cell = target['PokeDataBattle']
    unsupported = {k: v for k, v in row.items() if k not in known}
    pending, team = [], []
    for i in range(1, 7):
        key = f'poke{i}'
        creature = row.get(key)
        if not creature or creature['devId'] == 'DEV_NULL':
            team.append(None)
            continue
        plan = {k: v for k, v in creature.items() if k in cell and not k.startswith('waza')}
        extra = {k: v for k, v in creature.items() if k not in cell}
        if creature['devId'] not in species_symbols:
            pending.append(f'{key}.unmapped_species_symbol')
        if creature['item'] not in item_symbols:
            pending.append(f'{key}.unmapped_item_symbol')
        for slot in range(1, 5):
            name = f'waza{slot}'
            move = creature.get(name)
            if not move:
                continue
            move_id = move['wazaId']
            portable = move_id in ('WAZA_NULL', 'WAZA_NONE') or supported.get(move_id, False)
            if not portable:
                pending.append(f'{key}.{name}.missing_realtime_move')
            plan[name] = {'wazaId': move_id, 'isPlusWaza': False, 'za_realtime': portable}
            extra[name + '.pointUp'] = move.get('pointUp')
        team.append({'candidate': plan, 'unmapped_or_pending_source': extra})
    money = row['moneyRate']
    if not 0 <= money <= 255:
        pending.append('moneyRate.out_of_range')
    return {'source': source, 'ordinal': seq, 'id': row['trid'], 'category_hint': category(row['trid']),
            'battle_type': subtype, 'double': subtype == '_2vs2', 'team': team,
            'moneyRate_candidate': money if 0 <= money <= 255 else None,
            'source_only_root_fields': unsupported, 'source_ai_intent': {k: v for k, v in row.items() if k.startswith('ai')},
            'defaults': {'zaRank': None, 'megEvolution': False, 'lastHand': False, 'isOybn': False,
                         'ai_policy': 'existing native single-trainer profile when admitted'},
            'unmapped': pending, 'actor_or_trigger': None, 'native_admission_ready': False}


def stock_rows(source):
    if source.game:
        path = STOCK.split('.trpak/', 1)[1]
        with Game('sv', source=source) as archive:
            raw_schema = archive.read_required(path + '.bfbs')
            raw_stock = archive.read_required(path + '.bin')
        return Schema(raw_schema).decode(raw_stock)['values'], raw_schema, sha256(raw_stock).hexdigest()
    raw_stock = (W9 / f'violet/decoded/{STOCK}.json').read_bytes()
    raw_schema = (W9 / f'violet/packs/{STOCK}.bfbs').read_bytes()
    if (sha256(raw_stock).hexdigest(), sha256(raw_schema).hexdigest()) != (SOURCE_JSON_SHA, SOURCE_SCHEMA_SHA):
        raise ValueError('Cached Violet TrainerData authority changed.')
    return json.loads(raw_stock)['values'], raw_schema, SOURCE_JSON_SHA


def build(source=None):
    source = source or fixture_or_selected()
    if not source.game:
        fields.closed_admission()
    target = fields.project(('za',))['za']
    stock, raw_schema, source_sha = stock_rows(source)
    za_text = (W9 / fields.SCHEMAS['za'][0]).read_text(encoding='utf-8')
    moves = json.loads((W9 / 'za/decoded/param_ai/data/ai/waza/waza_param/waza_param_array.json').read_bytes())
    active_moves = {row['wazaId'] for layer in moves['values'] for row in layer['root']}
    supported = {key: value in active_moves for key, value in enums(za_text, 'WazaID').items()}
    item_symbols, species_symbols = [enums(za_text, name) for name in ('ItemID', 'DevID')]
    captured = {source.edition: stock}
    if not source.game:
        captured['compass'] = Schema(raw_schema).decode(compass.donor())['values']
        if tuple(map(len, captured.values())) != (756, 1162):
            raise ValueError('Expected the two released row counts.')
    rows = {source: [mapped_row(row, i, source, target, supported, item_symbols, species_symbols)
                     for i, row in enumerate(group)] for source, group in captured.items()}
    summaries = {source: {
        'rows': len(group), 'doubles': sum(row['double'] for row in group),
        'category_hints': dict(Counter(row['category_hint'] for row in group)),
        'row_review_codes': dict(Counter(f for row in group for f in row['unmapped'])),
        'source_only_root_fields': sorted({k for row in group for k in row['source_only_root_fields']}),
    } for source, group in rows.items()}
    new = {row['id'] for row in rows.get('compass', ())}
    ids = {row['id'] for row in rows[source.edition]}
    if not source.game and (len(new - ids) != 546 or len(new & ids) != 616):
        raise ValueError('Compass ID join disagrees with the released control.')
    receipt = {'groups': rows, 'summary': summaries, 'compass_only': sorted(new - ids),
               'source_stock_sha256': source_sha, 'ready_to_mount': False}
    if source.game:
        receipt['sv_identity'] = source.identity()
    return receipt


if __name__ == '__main__':
    source = fixture_or_selected()
    manifest = build(source)
    if source.game:
        destination = source.workspace(PRIVATE / 'chatgpt/J') / 'trainer_projection.json'
        payload = (json.dumps(manifest, indent=2, allow_nan=False) + '\n').encode()
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if destination.read_bytes() != payload:
                raise ValueError('Selected-source trainer projection changed')
        else:
            with destination.open('xb') as stream:
                stream.write(payload)
        out = sha256(payload).hexdigest()
    else:
        out = write_private('J', 'trainer_projection.json', manifest)
    print(json.dumps({'sha256': out, 'counts': {k: [v['rows'], v['doubles']]
                     for k, v in manifest['summary'].items()}, 'compass_only': len(manifest['compass_only'])}))
