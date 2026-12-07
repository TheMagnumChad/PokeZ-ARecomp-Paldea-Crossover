"""Read sealed DS bytes, exercise each trigger branch and check its capture policy."""

import json

import CL_raids as cl
import W4_scene_write as scene
import W5R_build as wild
import W6C_build as w6
import W9_boss_build as boss
from CH_services import world_roots
from DD_progress_flags import STORY
from DS_dlc_bosses import NAMES
from DS_dlc_run import AREA, PLAN, arrival, linked_root, probe_plan, read_stage
from W9_flat import Schema, guess
from W9_paldea_set import BATTLE_TYPE
from za_w4_area_layer import route


def dispatch(trigger, flags, work):
    def match(c):
        key, *rest = c['params']
        if c['name'] == 'work_condition' and c['op'] == 1:
            return work.get(key, 0) == int(rest[0])
        assert c['name'] == 'flag_condition' and c['op'] in (1, 2)
        return (key in flags) == (c['op'] == 1)
    branches = [b for b in trigger['branches'] if all(match(c) for group in b['conds'] for c in group)]
    assert len(branches) <= 1
    return branches[0]['cmds'][0] if branches else []


def verify(name):
    root, meta, _ = read_stage(name)
    listing = {r['logical_path']: r for r in meta['files']}
    def raw(path):
        return cl.checked(root / listing[path]['relative_file'], listing[path])
    def typed(key):
        schema, _, _ = wild.table(key)
        path = wild.TABLE_PATHS[key] + '.bin'
        return {r['Name' if key == 'transform' else 'id']: r for r in wild.rows_of(schema.decode(raw(path), enum_names=False))}
    talks = {r['params'][0]: r for r in w6.T.rows(raw(w6.MAP_TRIGGER)) if r['kind'] == 1 and r['params']}
    wins = {r['params'][0]: r for r in w6.T.rows(raw(cl.RESULT)) if r['params']}
    phases = {r['s0']: r for r in guess(raw(boss.BOSS_TABLE), depth=8)['s0']['items']}
    intros = {r['s0'] for r in guess(raw(BATTLE_TYPE), depth=8)['s0']['items']}
    spawners, encs, tf = (typed(k) for k in ('spawner', 'encount', 'transform'))
    path = w6.L['placement']
    npcs = boss.find_rows(Schema(w6._za(path + '.bfbs')).decode(raw(path + '.bin')))
    counts = dict(encounters=0, phases=0, capture_rows=0)
    for e in meta['encounters']:
        counts['encounters'] += 1
        tr = talks[e['npc']]
        assert not dispatch(tr, {e['won']}, {})
        state = {}
        if 'release' in e:
            assert not dispatch(tr, set(), state)
            state[e['release']['StateWorkName']] = 1
            assert not dispatch(tr, {e['won']}, state)
        cond, = npcs[e['npc']][1]['appearingConditionList']
        assert cond['element'][0]['param'] == [{'condition': 'flag_condition', 'op': 2, 'param': [e['won']]}]
        for variant in ('phases', 'strong'):
            if variant not in e:
                continue
            team = e[variant]
            flags = {STORY['paldea_clear']} if variant == 'strong' else set()
            command, = dispatch(tr, flags, state)
            assert command == {'code': 39, 'params': [team[0]['boss'], cl.START]}
            for i, p in enumerate(team):
                counts['phases'] += 1
                native = phases[p['boss']]
                assert native['s13'] in intros and native['s7'] == 'ba_battle_area_0359_01'
                assert native.get('s14') == (team[i + 1]['boss'] if i + 1 < len(team) else None)
                link, = spawners[native['s1']]['encountDataInfoList']
                enc = encs[link['encountDataId']]
                assert (enc['devNo'], enc['formNo'], enc['minLevel'], enc['maxLevel']) == (
                    p['za_dev'], p['za_form'], p['level'], p['level'])
                assert [m for m in enc['wazaList'].values() if m] == p['moves']
                assert (p['boss'] in wins) == (i + 1 == len(team))
            writes = dispatch(wins[team[-1]['boss']], flags, state)
            assert {cmd['params'][0] for cmd in writes} == (
                {e['won'], e['won_strong']} if variant == 'strong' and 'won_strong' in e else {e['won']})
            assert all(cmd['code'] == 8 and cmd['params'][1] == 'TRUE' for cmd in writes)
            assert not dispatch(wins[team[-1]['boss']], {e['won']}, state)
        for c in e['capture']:
            counts['capture_rows'] += 1
            spn = spawners[c['spawner']]
            gate, = spn['activationCondition'][0]['element'][0]['param']
            assert gate == {'condition': 'flag_condition', 'op': 1, 'param': [e['won']]}
            link, = [l for l in spn['encountDataInfoList'] if l['encountDataId'] == c['encount']]
            assert link['repopProbability'] == dict(afterCaptured=0, afterDefeated=100)
            row = encs[c['encount']]
            assert (row['devNo'], row['formNo'], row['minLevel']) == (c['za_dev'], c['za_form'], c['level'])
            point = tf[spn['appearanceSpawnerObjectInfoList'][0]['objectName']]['Position']
            assert max(abs(point[axis] - v) for axis, v in zip('XYZ', e['actor_xyz'])) < .001
    return meta, counts


def main():
    stock, counts = verify(NAMES['stock'])
    compass, other_counts = verify(NAMES['compass'])
    probe, probe_counts = verify(NAMES['probe'])
    assert counts == other_counts and counts['encounters'] == 33 and counts['phases'] == 45
    by_key = {e['key']: e for e in stock['encounters']}
    assert probe['encounters'] == [by_key['kitakami_okidogi']]
    assert not stock['compass'] and compass['compass']
    assert any(by_key[e['key']]['phases'] != e['phases'] for e in compass['encounters'])
    assert sum('release' in e for e in stock['encounters']) == 25
    turtle = by_key['terapagos']
    assert [p['form'] for p in turtle['phases']] == [0, 1, 2] and turtle['capture'][0]['za_form'] == 0
    assert turtle['site']['region'] == 'a_w23_d11' and turtle['interaction']['area'] == 'p1_db2v'
    assert by_key['bloodmoon']['capture'][0]['za_form'] == 1
    assert all(e['site']['area'] == 'p1_az0b' for e in stock['encounters'] if e['key'].startswith('sdc02_sub_'))
    # The sealed Kitakami predecessor supplies the same scene format for testing
    # the two root variants. The replay independently verifies the actual parity stack.
    root, members = world_roots('p1_dlc1')
    assert len(members) == 2
    for path, member in members.items():
        before = cl.checked(root / path, member)
        patched = linked_root(before, AREA)
        assert len(scene.parse(patched)['deps']) == len(scene.parse(before)['deps']) + 2
        try:
            linked_root(patched, AREA)
        except ValueError:
            pass
        else:
            raise AssertionError('Duplicate field link accepted')
    assert route(AREA, arrival(probe))
    plan = json.loads(PLAN.read_bytes())
    assert probe_plan() == plan and len(plan['capture_frames']) <= 18 and plan['stop_frame'] <= 16200
    for event in plan['input'].split(','):
        start, _, duration = event.split(':')
        assert int(start) + int(duration) <= plan['stop_frame']
    print('DS static fixtures passed', counts, probe_counts)


if __name__ == '__main__':
    main()
