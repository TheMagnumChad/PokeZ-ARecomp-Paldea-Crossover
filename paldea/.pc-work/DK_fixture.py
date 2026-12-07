"""Static fixtures using the published DK binaries and independent source-table reads."""
from itertools import product
from pathlib import Path
import json
import math

import W6C_flat as flat
import W6C_scene as sc
from BO_check import contract
from AS_run_w18_mega import read_source
from DK_league import BADGES, B, CHAMPION, GYMS, ROLES, STAGES, placements, role_ids, scene, trigger, w
from DK_run import outcome, verify


def opens(row, flags):
    def matches(condition):
        value = condition['params'][0] in flags
        return value if condition['op'] == 1 else not value
    return any(all(any(matches(c) for c in group) for group in branch['conds']) for branch in row['branches'])


def check():
    profile = w.PROFILE
    raw = (STAGES/profile/'manifest.json').read_bytes()
    stage,m = verify(profile, w.sha(raw))
    root = stage/'romfs'
    p = B.L
    sv = w.read_sv()
    za = w.read_za()
    assert len(m['actors']) == 14
    count = sum(len(a['variants']) for a in m['actors'])
    assert count == (48 if profile=='compass' else 16)
    def table(name):
        return (root/p[name]).read_bytes()
    src_moves = sv['sv_enums']['WazaID']
    trainer = {r['trid']:r for r in za['schema'].decode(table('trdata'),enum_names=False)['values']}
    battles = table('btl')
    battle_rows = {}
    buf = flat.Buf(battles)
    for pos in flat._rows(battles):
        entry = buf.table(pos)
        if entry.off(0) and buf.string(entry.field_at(0)).startswith('btl_pld_w6t_dk_'):
            row = {f's{slot}':buf.string(entry.field_at(slot)) for slot in (0,1,2,12)}
            assert row['s0'] not in battle_rows
            battle_rows[row['s0']] = row
    assert len(battle_rows)==count
    if m['stage'].endswith(('-tf4', '-tf6', '-tf7')):
        assert p['talk'] not in m['files']
        contacts = trigger.rows((root/B.MAP_TRIGGER).read_bytes())
    else:
        contacts = trigger.rows(table('talk'))[:trigger.wildcard_talk_index(table('talk'))]
    wins = trigger.rows(table('result'))
    spawns={}
    for path in root.rglob('*placement_npc_spawner_dkl_*.trscn'):
        if path.stem.endswith('_0'):
            continue
        for obj in scene.parse(path.read_bytes())['objects']:
            name=sc.name(obj)
            B.check_spawner(obj,name)
            assert name not in spawns
            _, rot, xyz = sc.pose(obj)
            spawns[name]=(xyz,rot)
    assert len(spawns)==14
    key=p['transform']+'.bin'
    from DK_league import base_overlay
    base=base_overlay(profile)/'mods'/m['base_mod']/'romfs'
    if m['stage'].endswith(('-tf4', '-tf6', '-tf7')):
        expected, _ = B.build_npc_talk([a['npc'] for a in m['actors']], base=(base/B.NPC_TALK).read_bytes())
        assert (root/B.NPC_TALK).read_bytes() == expected
    transforms = []
    for actor, (_, yaw, _) in zip(m['actors'], placements(), strict=True):
        name = actor['spawner']
        assert math.dist(spawns[name][1], (0, yaw, 0)) < 1e-6
        transforms.append((name, actor['position'], [0., math.degrees(yaw), 0.]))
    B.check_transform((base/key).read_bytes(),(root/key).read_bytes(),transforms)
    for i,actor in enumerate(m['actors']):
        role=actor['role']
        npc=actor['npc']
        won=role_ids(role)['flag']
        talk,=[r for r in contacts if r['params']==[npc]]
        assert math.dist(spawns[actor['spawner']][0],actor['position'])<.001
        assert len(list(root.rglob(actor['court']+'.trscn')))==1
        if i<8:
            own=f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{GYMS[i][0].upper()}'
            for bits in product((False,True),repeat=8):
                flags={b for b,on in zip(BADGES,bits) if on}
                assert opens(talk,flags)==(own not in flags and len(flags)>=i)
                assert not opens(talk,flags|{won})
        else:
            needed=set(BADGES)
            if i>=12:
                needed.update(role_ids(k)['flag'] for k,_ in ROLES[8:i])
            assert opens(talk,needed) and not opens(talk,needed|{won})
            assert all(not opens(talk,needed-{f}) for f in needed)
        assert {b['cmds'][0][-1]['params'][0] for b in talk['branches']} == {actor['variants'][actor['default']]['ids']['btl']}
        for key,v in actor['variants'].items():
            ids=v['ids']
            source=sv['trdata'][key]
            row=trainer[ids['trid']]
            assert row['moneyRate']==source['moneyRate'] and not row['aiDouble']
            battle=battle_rows[ids['btl']]
            assert (battle['s1'],battle['s2'],battle['s12'])==(ids['trid'],npc,actor['court'])
            for n in range(1,7):
                src=source[f'poke{n}']
                dst=row[f'poke{n}']
                if src['devId']=='DEV_NULL':
                    assert dst['devId']==0
                    continue
                info=v['team'][n-1]
                assert dst['devId']==za['enums']['DevID'].get(info['za'],info['za'])
                assert dst['formId']==info.get('za_form',0)
                assert dst['level']==src['level']
                assert all(dst[f'waza{j}']['wazaId']==src_moves[src[f'waza{j}']['wazaId']] for j in range(1,5))
                assert info['gem_type']==src['gemType']
                if 'held_item' in info:
                    assert dst['item']==info['held_item']
            win,=[r for r in wins if r['kind']==12 and r['params']==[ids['btl']]]
            assert wins.index(win) < next(i for i,r in enumerate(wins) if r['kind']==12 and r['params'] is None)
            assert not any(r['kind']==13 and r['params']==[ids['btl']] for r in wins)
            assert opens(win,set()) and not opens(win,{won})
            cmds=win['branches'][0]['cmds'][0]
            assert cmds[0]=={'code':8,'params':[won,'TRUE']}
            if i<8:
                assert cmds[1]=={'code':8,'params':[own,'TRUE']}
                assert cmds[2]=={'code':25,'params':[actor['reward']['operand'],'1']}
            elif i==12:
                assert cmds[1]=={'code':8,'params':[CHAMPION,'TRUE']}
    if profile=='stock':
        before=outcome(read_source(),contract(),m['actors'][0])
        assert before['win'] is False and before['badge'] is False and before['tm']==0
        plan_name = ('DK_katy_cortondo_01-tf7.json' if m['stage'].endswith('-tf7') else
                     'DK_katy_cortondo_01-tf6.json' if m['stage'].endswith('-tf6') else
                     'DK_katy_cortondo_01-tf4.json' if m['stage'].endswith('-tf4') else 'DK_katy_cortondo_01.json')
        plan=json.loads(Path(__file__).with_name(plan_name).read_bytes())
        if not m['stage'].endswith('-tf1'):
            assert plan['w6t_ingredient']['league_sha256']==w.sha(raw)
        else:
            assert m['base_sha256']==w.sha((base_overlay(profile)/'overlay-manifest.json').read_bytes())
    print(f'{profile}: {count} full teams, 14 registered spawners, victory rewards and gates passed')


if __name__=='__main__':
    check()
