"""TM (W13): Blueberry mission rewards and League Club board costs, projected from the validated Compass layer.

Same two overlays as AU_compass_overlays.py (format w13-bp-policy-v1: full stock rows in stock order, overrides only
for changed BP fields with the stock value beside the Compass value) but built at install time from the player's own
Violet 4.0.0 plus the built-in Compass delta (sv_source.compass), not from the Compass ZIP. Where the AU files exist
the result must equal them (oracle), which keeps both producers honest.

Output (private D:, new stage, never overwrites): private/w13/bp-policy-01/{blueberry-mission-rewards,league-club-board-costs}/
  AU_policy.json, AU_overlay_manifest.json  + manifest.json at the stage root (layer identity, digests)

  TM_bp_policy.py            summary, writes nothing
  TM_bp_policy.py --stage    write the stage
  TM_bp_policy.py --check    rebuild in memory and compare with the stage (and the AU oracle when present)
Data-only: the Z-A mission/board flows and BP ledger still have to read these overlays (see AU_compass_first.md).
Static only: no game, no compiler, no lock.
"""
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'w13' / 'bp-policy-01'
AU_ROOT = PRIVATE / 'w13'
MEMBERS = {'missions': 'world/data/club/MissionInfo/MissionInfo_array',
           'board': 'world/data/club/ClubRoomBoardInfo/ClubRoomBoardInfo_array'}
# feature, role, key fields, mutable (policy) fields, expected counts
FEATURES = (('blueberry-mission-rewards', 'missions', ('id', 'category', 'type'), ('reward_bp', 'reroll_bp', 'weight'),
             {'rows': 64, 'overrides': 64, 'reward_bp': 64, 'reroll_bp': 40, 'weight': 11}),
            ('league-club-board-costs', 'board', ('name_label',), ('buy_bp',),
             {'rows': 27, 'overrides': 10, 'buy_bp': 10}))


def mission_row(v):
    m = v['mission_info']
    return {'category': m['mission_category'], 'type': m['mission_type'], 'id': m['mission_id'], 'goal': m['goal'],
            'reward_bp': m['reward_bp'], 'reroll_bp': m['reload_bp'], 'release_condition': m['mission_release_type'],
            'grade': m['mission_grade'], 'difficulty': m['difficulty'], 'weight': m['weight']}


def board_row(v):
    return {'name_label': v['name_label'], 'buy_bp': v['bp'], 'info_type': v['info_type'], 'club_type': v['club_type'],
            'lock_type': v['lock_type'], 'lock_target': v['locked_board'], 'lock_view_type': v['lock_view_type'],
            'display_sort': v['sort_index'], 'once': bool(v['once']), 'contents_label': v['contents_label'],
            'reward_label': v['reward_label']}


PROJECT = {'missions': mission_row, 'board': board_row}


def overlay(stock, donor, keys, mutable):
    """Pure: keyed override table. Raises on identity or non-policy differences it cannot represent."""
    def ident(r):
        return tuple(r[k] for k in keys)
    by_key = {ident(r): r for r in donor}
    if len(by_key) != len(donor) or len(stock) != len(donor) or {ident(r) for r in stock} != by_key.keys():
        raise ValueError('Stock and Compass row identities differ or repeat')
    overrides, counts, preserved = [], {}, {}
    for before in stock:
        after = by_key[ident(before)]
        fields = {}
        for f in before:
            if before[f] == after[f]:
                continue
            if f in mutable:
                if not all(isfinite(r[f]) and r[f] >= 0 for r in (before, after)):
                    raise ValueError(f'Invalid BP policy value in {f}')
                fields[f] = {'stock': before[f], 'compass': after[f]}
                counts[f] = counts.get(f, 0) + 1
            else:
                preserved[f] = preserved.get(f, 0) + 1
        if fields:
            overrides.append({'key': dict(zip(keys, ident(before))), 'fields': fields})
    return {'key_fields': list(keys), 'stock_rows': stock, 'overrides': overrides}, counts, preserved


def jb(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def build():
    from sv_source import compass, read_layered
    from W9_flat import Schema
    layer = compass()
    paths = [p + e for p in MEMBERS.values() for e in ('.bin', '.bfbs')]
    comp = read_layered(paths, layer, seconds=300, limit=1 << 30)
    stock = read_layered(paths, None, seconds=300, limit=1 << 30)
    files, report, owners = {}, {}, {}
    for feature, role, keys, mutable, expected in FEATURES:
        p = MEMBERS[role]
        schema = Schema(comp[p + '.bfbs'][1])
        rows = {side: [PROJECT[role](v) for v in schema.decode(src[p + '.bin'][1], enum_names=False)['values']]
                for side, src in (('stock', stock), ('compass', comp))}
        owners[feature] = comp[p + '.bin'][0]
        table, counts, preserved = overlay(rows['stock'], rows['compass'], keys, mutable)
        got = {'rows': len(rows['stock']), 'overrides': len(table['overrides']), **counts}
        if got != expected or preserved:
            raise ValueError(f'{feature}: counts {got} / non-policy differences {preserved} disagree with {expected}')
        if role == 'missions':
            if any(o['fields']['reward_bp']['compass'] <= o['fields']['reward_bp']['stock'] for o in table['overrides']):
                raise ValueError('Expected every mission reward to increase')
        elif any(o['fields']['buy_bp']['compass'] >= o['fields']['buy_bp']['stock'] for o in table['overrides']):
            raise ValueError('Expected every changed board price to decrease')
        payload = jb(table)
        manifest = jb({'format': 'w13-bp-policy-v1', 'feature': feature, 'target': 'unified-za',
                       'mount': 'keyed policy provider required',
                       'source': {'member': p + '.bin', 'layer_owner': owners[feature],
                                  'stock_sha256': sha256(stock[p + '.bin'][1]).hexdigest(),
                                  'compass_sha256': sha256(comp[p + '.bin'][1]).hexdigest()},
                       'stock_rows': got['rows'], 'overridden_rows': got['overrides'], 'changed_by_field': counts,
                       'files': [{'relative_file': 'AU_policy.json', 'size': len(payload),
                                  'sha256': sha256(payload).hexdigest()}]})
        files[feature] = {'AU_policy.json': payload, 'AU_overlay_manifest.json': manifest}
        report[feature] = got
    root = {'kind': 'tm_bp_policy', 'compass': layer.identity(), 'owners': owners, 'report': report,
            'files': {f'{ft}/{n}': {'bytes': len(b), 'sha256': sha256(b).hexdigest()}
                      for ft, fs in files.items() for n, b in fs.items()}}
    return files, root


def au_oracle(files):
    """AU_policy.json (ZIP-built) must equal the layer-built policy; the manifest differs by design (source block)."""
    out = {}
    for feature, fs in files.items():
        au = AU_ROOT / feature / 'AU_policy.json'
        out[feature] = au.read_bytes() == fs['AU_policy.json'] if au.is_file() else None
    return out


def main(argv):
    files, root = build()
    oracle = au_oracle(files)
    if '--stage' in argv:
        if OUT.exists():
            raise FileExistsError(f'{OUT} exists; use a new revision')
        for ft, fs in files.items():
            (OUT / ft).mkdir(parents=True)
            for n, b in fs.items():
                (OUT / ft / n).write_bytes(b)
        (OUT / 'manifest.json').write_text(json.dumps(root, indent=1) + '\n', encoding='utf-8')
    if '--check' in argv:
        staged = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
        same = staged == json.loads(json.dumps(root)) and all(
            (OUT / ft / n).read_bytes() == b for ft, fs in files.items() for n, b in fs.items())
        print(json.dumps({'stage_equal': same, 'au_oracle_equal': oracle}))
        return 0 if same and all(v is not False for v in oracle.values()) else 1
    print(json.dumps({'report': root['report'], 'au_oracle_equal': oracle}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
