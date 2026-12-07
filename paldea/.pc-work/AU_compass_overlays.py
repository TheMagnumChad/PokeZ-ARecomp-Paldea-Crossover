"""Stage or verify the two W13 Blueberry policy overlays without native work."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

import M_compass_tables as policy
import violet_compass_blueberry_board_typed as original


PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TASK_M = PRIVATE / 'chatgpt/M/compass_policies_01.json'
TASK_M_SHA = 'c6401c60e0aa864f3a3de05120f59658c830117c39d4eb8090cfec16af489211'
FEATURES = (
    ('missions', 'blueberry-mission-rewards', ('id', 'category', 'type'),
     ('reward_bp', 'reroll_bp', 'weight'), (64, 64, 40, 11)),
    ('board', 'league-club-board-costs', ('name_label',), ('buy_bp',), (27, 10)),
)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def sealed_stock():
    source, envelopes = original.source, original.envelopes
    extent = original.admission()
    before = source.stamp(source.IMAGE)
    if before[0] != source.ROMFS_SIZE:
        raise ValueError('The original Violet image extent changed')
    budget = source._Budget()
    budget.deadline = monotonic() + 20
    with source.IMAGE.open('rb') as stream:
        stock, _ = original.stock(envelopes.Archive(source.IMAGE, stream, budget), extent)
    if source.stamp(source.IMAGE) != before:
        raise ValueError('The original Violet image changed during the read')
    return stock


def overlay(stock, donor, keys, mutable, expected):
    def identity(row):
        return tuple(row[name] for name in keys)

    source = {identity(row): row for row in donor}
    stock_keys = {identity(row) for row in stock}
    if len(stock) != len(donor) or len(stock_keys) != len(stock) or stock_keys != source.keys():
        raise ValueError('Stock and Compass row identities differ or repeat')
    overrides, preserved_differences, counts = [], Counter(), Counter()
    for before in stock:
        after = source[identity(before)]
        if before.keys() != after.keys():
            raise ValueError('Stock and Compass row fields differ')
        fields = {}
        for field in before:
            if before[field] == after[field]:
                continue
            if field in mutable:
                if not all(isfinite(row[field]) and row[field] >= 0 for row in (before, after)):
                    raise ValueError(f'Invalid BP policy value in {field}')
                fields[field] = {'stock': before[field], 'compass': after[field]}
                counts[field] += 1
            else:
                preserved_differences[field] += 1
        if fields:
            overrides.append({'key': dict(zip(keys, identity(before), strict=True)), 'fields': fields})
    if (len(stock), *(counts[field] for field in mutable)) != expected:
        raise ValueError('Stock or Compass policy counts disagree with the released comparison')
    return {'key_fields': keys, 'stock_rows': stock, 'overrides': overrides}, counts, preserved_differences


def build():
    projected = TASK_M.read_bytes()
    if sha256(projected).hexdigest() != TASK_M_SHA:
        raise ValueError('The released Task M companion projection changed')
    projected = json.loads(projected)['blueberry_bp_and_fixed_source_policies']
    stock, donor = sealed_stock(), original.donor()
    outputs = {}
    for role, feature, keys, mutable, expected in FEATURES:
        member, stock_size, stock_sha, donor_size, donor_sha = policy.TABLES[role]
        base, candidate = stock[member], donor[member]
        if ((len(base), sha256(base).hexdigest(), len(candidate), sha256(candidate).hexdigest())
                != (stock_size, stock_sha, donor_size, donor_sha)):
            raise ValueError(f'The released {role} table bytes changed')
        decode = getattr(policy, role)
        base_rows, donor_rows = decode(base), decode(candidate)
        if donor_rows != projected[role]:
            raise ValueError(f'The exact donor disagrees with the Task M {role} projection')
        layer, counts, preserved = overlay(base_rows, donor_rows, keys, mutable, expected)
        if role == 'missions':
            distribution = Counter()
            for change in layer['overrides']:
                fields = change['fields']
                reward = fields['reward_bp']
                if reward['compass'] <= reward['stock']:
                    raise ValueError('Expected every mission reward to increase')
                reroll = fields.get('reroll_bp')
                if reroll:
                    distribution['lower' if reroll['compass'] < reroll['stock'] else 'higher'] += 1
            if distribution != {'lower': 29, 'higher': 11} or preserved:
                raise ValueError('Mission reroll or non-policy fields disagree with the released comparison')
        elif any(change['fields']['buy_bp']['compass'] >= change['fields']['buy_bp']['stock']
                 for change in layer['overrides']):
            raise ValueError('Expected every changed board price to decrease')
        payload = json_bytes(layer)
        filename = 'AU_policy.json'
        manifest = json_bytes({
            'format': 'w13-bp-policy-v1', 'feature': feature, 'target': 'unified-za',
            'mount': 'keyed policy provider required',
            'source': {'member': member, 'stock_version': 'Violet 4.0.0', 'stock_sha256': stock_sha,
                       'compass_version': '2.1.1.1', 'compass_sha256': donor_sha,
                       'task_m_projection_sha256': TASK_M_SHA, 'byte_diff': policy.byte_diff(base, candidate)},
            'stock_rows': len(base_rows), 'overridden_rows': len(layer['overrides']),
            'changed_by_field': dict(counts), 'non_policy_donor_differences_preserved_as_stock': dict(preserved),
            'files': [{'relative_file': filename, 'size': len(payload), 'sha256': sha256(payload).hexdigest()}],
        })
        outputs[feature] = {filename: payload, 'AU_overlay_manifest.json': manifest}
    return outputs


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Rebuild in memory and verify existing files.')
    args = parser.parse_args()
    outputs = build()
    targets = {PRIVATE / 'w13' / feature / filename: payload for feature, files in outputs.items()
               for filename, payload in files.items()}
    for target, body in targets.items():
        if target.is_file() and target.read_bytes() == body:
            continue
        if args.check or target.exists():
            raise ValueError(f'Missing or different staged file: {target}')
    for target, body in targets.items():
        if not args.check and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(body)
        if target.read_bytes() != body:
            raise ValueError(f'Staged file did not verify: {target}')
        print(f'{sha256(body).hexdigest()}  {len(body):>6}  {target}')


if __name__ == '__main__':
    main()
