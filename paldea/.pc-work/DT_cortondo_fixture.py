"""Source-bound static readback for a sealed Cortondo DT release."""
import argparse
import copy
import json
import math
from unittest.mock import patch

import DT_town_npcs as dt


def fixture(label):
    release = dt.release_dir(label)
    manifest = dt.check(label)
    info = manifest['areas'][dt.AREA]
    rows = json.loads((release / 'placements.json').read_bytes())
    pending = json.loads((release / 'pending.json').read_bytes())
    source = {r['id']: dict(r, xyz=list(r['xyz'])) for r in dt.records()}
    assert len(source) == len(rows) + len(pending) == 34
    assert source.keys() == {r['id'] for r in rows + pending}
    for r in rows + pending:
        for key in ('town', 'descriptor', 'appearance', 'xyz', 'yaw', 'movement', 'lines'):
            assert r[key] == source[r['id']][key], (r['name'], key)
        assert r['town'] == 't03' and r['movement'] == 'stand'
    witness, = [r for r in rows if r['name'] == 't03_tr0790_adultf_No014']
    assert witness['appearance'] == 'tr0790_00_00_race00'
    assert math.dist(witness['xyz'], [1434.0061, 106.04672, -1679.46045]) < .001
    assert abs(witness['yaw'] - 2.68301) < .0001
    assert [(l['kind'], l['label']) for l in witness['lines']] == [
        ('talk', 't03_14'), ('bubble', 'popup_t03_npc14')]

    # Place the source actor below a rotated carrier to expose use of holder-local coordinates.
    raw = dt.towns._violet([dt.towns.WORLD_NPC])[dt.towns.WORLD_NPC]
    actor = dt.sw.parse(raw)['objects'][witness['ordinal']]
    carrier = copy.deepcopy(actor)
    carrier['children'] = [actor]
    dt.pose.set_pose(carrier, translation=[10, 2, 3], rotation=[0, math.pi/2, 0])
    dt.pose.set_pose(actor, translation=[0, 1, 2], rotation=[0, .35, 0])
    rider, = dt.humans(carrier)
    assert rider['descriptor'] == witness['descriptor'] and rider['lines'] == witness['lines']
    assert math.dist(rider['xyz'], [12, 3, 3]) < .001
    assert abs(rider['yaw'] - (math.pi/2 + .35)) < .001
    with patch.object(dt, 'model_map', return_value={}):
        ready, todos, _ = dt.resolve([source[witness['id']]])
        assert not ready and len(todos) == 1 and 'template_id' not in todos[0]

    base = release / dt.AREA
    def read(path):
        return dt.target(base, path).read_bytes()
    def table(path):
        return dt.za.Schema(dt.za._za(path+'.bfbs')).decode(read(path+'.bin'))
    leaf, = [p for p in info['files'] if p.endswith('_dt_t03.trscn')]
    scene = dt.sw.parse(read(leaf))
    spawners = {dt.pose.name(o): o for o in scene['objects']}
    assert spawners.keys() == {r['spawner'] for r in rows}
    dt.za.check_transform(dt.za._za(dt.za.L['transform']+'.bin'), read(dt.za.L['transform']+'.bin'),
                          dt.za.transform_rows([scene]))
    assets = {x['assetId']: x for x in table(dt.za.L['asset'])['root']}
    placements = {x['id']: x for g in table(dt.za.L['placement'])['values'] for x in g['root']}
    templates = {x['id']: x for x in table(dt.OBJTEMP)['root']}
    assert {k for k in placements if k.startswith('npc_dt_')} == {r['id'] for r in rows}

    raw = read(dt.za.NPC_TALK)
    start = len(dt.flat._rows(dt.za._za(dt.za.NPC_TALK)))
    talks = {}
    for i in range(start, len(dt.flat._rows(raw))):
        talk = dt.flat.row_tree(raw, i)
        entry, = talk['s1']['_vt']
        talks[talk['s0']] = entry
    added = dt.za.T.rows(read(dt.za.MAP_TRIGGER))[len(dt.za.T.rows(dt.za._za(dt.za.MAP_TRIGGER))):]
    spoken = {r['id'] for r in rows if any(l['kind'] == 'talk' and not l['condition'] for l in r['lines'])}
    assert len(added) == len(spoken)
    assert all(t['kind'] == 1 and len(t['params']) == 1 for t in added)
    assert {t['params'][0] for t in added} == spoken
    assert talks.keys() == {r['id'] for r in rows if any(not l['condition'] for l in r['lines'])}
    for r in rows:
        obj = spawners[r['spawner']]
        dt.za.check_spawner(obj, r['spawner'])
        _, rotation, position = dt.pose.pose(obj)
        assert math.dist(position, r['xyz']) < .001 and abs(rotation[1] - r['yaw']) < .0001
        placement = placements[r['id']]
        spawner, = placement['appearingConditionList'][0]['spawnerObjectInfoList']
        assert (spawner['objectName'], spawner['createScenePath']) == (r['spawner'], dt.za.HOLDER)
        asset, = assets[placement['assetId']]['npcInfoList']
        assert asset['objectTemplateId'] == r['template_id']
        pack = json.loads((dt.cast.ROOT/r['key']/'pack-manifest.json').read_bytes())
        assert templates[r['template_id']] == pack['template']
        entry = talks.get(r['id'], {})
        for kind, slot in [('talk', 's1'), ('bubble', 's2')]:
            want = [dt.output_label(l['bank'], l['label']) for l in r['lines']
                    if l['kind'] == kind and not l['condition']]
            got = [(line['s1'], line['s0']) for line in entry.get(slot, {}).get('_vt', [])]
            assert got == [(dt.BANK, label) for label in want]
    wanted = {(l['bank'], l['label']) for r in rows for l in r['lines']}
    for lang, src_lang in dt.SV_LANG.items():
        prefix = f'ik_message/dat/{lang}/script/{dt.BANK}'
        staged = dt.msg.Msg(read(prefix+'.dat'), read(prefix+'.tbl'))
        banks = {bank: f'message/dat/{src_lang}/script/{bank}' for bank, _ in wanted}
        original = dt.towns._violet([p+ext for p in banks.values() for ext in ('.dat', '.tbl')])
        books = {bank: dt.msg.Msg(original[p+'.dat'], original[p+'.tbl']) for bank, p in banks.items()}
        for bank, line in wanted:
            value = books[bank].get(line)
            assert value is not None and staged.get(dt.output_label(bank, line)) == value
    root = dict(label=dt.AREA, default=dt.sw.DEFAULT, flag=1, objects=[], deps=[])
    patched = dt.sw.parse(dt.patch_root(dt.sw.write(root), dt.AREA, info['link']))
    assert patched['deps'] == [info['link']]
    return f"{len(rows)} placements, {9*len(rows)} transform registrations, {len(talks)} dialogue rows, {len(spoken)} spoken triggers"


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release')
    print(fixture(parser.parse_args().release))
