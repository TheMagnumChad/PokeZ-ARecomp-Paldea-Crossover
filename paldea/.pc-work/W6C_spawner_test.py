"""Static binding check for every staged W6 placement spawner (fix child of Claude-lead, 2026-11-30).

Why: w6c-yng1-a02 read the W6C container, holder and spawner leaf but never spawned an NPC. Every stock spawner
GluePlugin (1,056 in t1_placement_npc_spawner_always, and the Academy Driver that does render) carries the same
32-hex glue type 'c9a177e9...'; W6C/W6T had written a new per-object hash there, so the spawner script never bound.

For each current W6C stage and the stock Paldea W6T stage this checks, without a game:
  1. every ObjectTemplate in every spawner leaf passes W6C_build.check_spawner (stock glue type, stock .trsot,
     stock child shape) and has a non-default translation;
  2. its name joins exactly one placement row (the staged table) whose createScenePath holder is a staged scene label,
     or it is the proof's stock Driver control (stock row, stock asset);
  3. each joined row's assetId has exactly one staged npc_asset_data row;
  4. stock rows of both tables are unchanged and in order (re-decoded from the staged bytes);
  5. (Fix 2, from w6c-04 / proof-03) every new spawner name has exactly one placement_npc_spawner_transform row in
     each of the 9 stock Driver groups, at its scene translation, AttachTransformEnable false; stock transform rows
     unchanged. Exceptions: the stock Driver control (stock rows) and the proof's south negative control (none).
The placement rows must remain in the stock Driver group. Stock appearances are reused where possible.

  W6C_spawner_test.py        (codex 3.12 python -B, PYTHONIOENCODING=utf-8)  static, D: reads only."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
import W6C_build as B  # noqa: E402
import W6C_scene as S  # noqa: E402
from W9_flat import Schema  # noqa: E402

PRIVATE = B.PRIVATE


def decode(key, body):
    return Schema(B._za(B.L[key] + '.bfbs')).decode(body)


def check_stage(romfs, manifest, label):
    files = {rel: (romfs / rel).read_bytes() for rel in manifest['files']}
    placement = decode('placement', files[B.L['placement'] + '.bin'])
    asset = decode('asset', files[B.L['asset'] + '.bin'])
    stock_p, stock_a = decode('placement', B._za(B.L['placement'] + '.bin')), decode('asset', B._za(B.L['asset'] + '.bin'))
    old_groups, groups = stock_p['values'], placement['values']
    assert len(old_groups) == len(groups), f'{label}: placement group count changed'
    driver_group, = (i for i, group in enumerate(old_groups)
                     if any(r['id'] == 'npc_driver_A01_r03_003' for r in group['root']))
    for i, (old, current) in enumerate(zip(old_groups, groups)):
        if i == driver_group:
            assert current['root'][:len(old['root'])] == old['root'], f'{label}: stock Driver group rows changed'
        else:
            assert old == current, f'{label}: unexpected change in placement group {i}'
    assert asset['root'][:len(stock_a['root'])] == stock_a['root'], f'{label}: stock asset rows changed'
    by_object = {}
    for group_index, g in enumerate(groups):
        for r in g['root']:
            for a in r['appearingConditionList'] or []:
                for i in a['spawnerObjectInfoList'] or []:
                    by_object.setdefault(i['objectName'], []).append((group_index, r, i))
    assets = {}
    for r in asset['root']:
        assets.setdefault(r['assetId'], []).append(r)
    expected = {npc: model for npc, _, model in B.trainer_npcs()}
    if manifest.get('qa_only'):
        expected = {npc: proof['model_id'] for npc, proof in manifest['proof_npcs'].items()}
    expected.update({r['npc']: r['model_id'] for r in manifest.get('trainers', [])})
    labels = set()
    leaves = []
    for rel, body in files.items():
        if rel.endswith('.trscn') and not rel.endswith('_0.trscn'):
            sc = W.parse(body)
            labels.add(sc['label'])
            if 'placement_npc_spawner' in sc['label']:
                leaves.append((rel, sc))
    tf_rows = None
    if B.L['transform'] + '.bin' in files:
        tf = decode('transform', files[B.L['transform'] + '.bin'])
        stock_tf = decode('transform', B._za(B.L['transform'] + '.bin'))
        assert len(tf['values']) == len(stock_tf['values']), f'{label}: transform group count changed'
        tf_groups = [i for i, g in enumerate(stock_tf['values']) if any(r['Name'] == B.TRANSFORM_KEY for r in g['root'])]
        assert len(tf_groups) == 9, f'{label}: Driver transform groups'
        for old, cur in zip(stock_tf['values'], tf['values']):
            assert cur['root'][:len(old['root'])] == old['root'], f'{label}: stock transform rows changed'
        tf_rows = {}
        for i, g in enumerate(tf['values']):
            for r in g['root']:
                tf_rows.setdefault(r['Name'], []).append((i, r))
        for i, (old, cur) in enumerate(zip(stock_tf['values'], tf['values'])):
            if i not in tf_groups:
                assert old == cur, f'{label}: transform group {i} changed'
    n = 0
    for rel, sc in leaves:
        assert files[rel] == files[rel[:-6] + '_0.trscn'], f'{rel}: numbered copy differs'
        for o in sc['objects']:
            name = S.name(o)
            B.check_spawner(o, name)
            t = S.pose(o)[2]
            assert t and any(abs(v) > 1 for v in t), f'{name}: no translation'
            rows = by_object.get(name, [])
            assert len(rows) == 1, f'{name}: {len(rows)} placement rows'
            group_index, row, info = rows[0]
            assert group_index == driver_group, f'{name}: outside the stock Driver group'
            assert info['createScenePath'] == B.HOLDER and B.HOLDER in labels, f'{name}: stock holder missing'
            appearance, = assets.get(row['assetId'], [])
            variant, = appearance['npcInfoList']
            assert variant['gender'] == 2, f'{name}: appearance selector is not the stock generic selector'
            if name == B.PROOF_CONTROL[0]:
                assert row['id'] == 'npc_driver_A01_r03_003' and variant['objectTemplateId'] == 84
            else:
                assert variant['objectTemplateId'] == expected[row['id']], f'{name}: wrong appearance model'
            if tf_rows is not None:
                got = tf_rows.get(name, [])
                if name == B.PROOF_CONTROL[0]:
                    assert all(r['Position']['X'] < 0 for _, r in got) and len(got) == 9, f'{name}: stock rows'
                elif manifest.get('qa_only') and name == B.PROOF_NO_TRANSFORM:
                    assert not got, f'{name}: negative control must have no transform row'
                else:
                    assert sorted(i for i, _ in got) == tf_groups, f'{name}: transform rows {len(got)}'
                    for _, r in got:
                        assert not r['AttachTransformEnable']
                        assert all(abs(r['Position'][a] - v) < 1e-3 for a, v in zip('XYZ', t)), f'{name}: transform pos'
            n += 1
    return n, len(leaves)


def main():
    out = {}
    for stage in B.STAGES:
        B.use_stage(stage)
        m = json.loads((B.OVERLAY / 'overlay-manifest.json').read_text())
        assert m['stage'] == stage and m['spawner_glue'] == B.SPAWNER_GLUE
        n, leaves = check_stage(B.ROMFS, m, stage)
        out[stage] = {'spawners': n, 'leaves': leaves}
    import W6T_trainers as T
    m = json.loads((T.OVERLAY / 'overlay-manifest.json').read_text(encoding='utf-8'))
    assert m['stage'] == T.STAGE and m['spawner_glue'] == B.SPAWNER_GLUE
    n, leaves = check_stage(T.ROMFS, m, T.STAGE)
    out[T.STAGE] = {'spawners': n, 'leaves': leaves}
    assert out[B.TRAINER_STAGE]['spawners'] == 5 and out[B.PROOF_STAGE]['spawners'] == 5
    assert n == 5 + m['counts']['converted']
    print(json.dumps(out, indent=1))
    print('W6 spawner binding check passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
