"""Read back both immutable DW overlays and exercise their room mounts on private copies."""
import json
import math
import posixpath
from pathlib import Path
from tempfile import TemporaryDirectory

import DW_league as dw
import DW_platforms as platforms
from DW_league import B, ce, cl, dk, du, scene, w
from DK_fixture import opens
from DK_run import verify
from W6C_scene import name, pose


def check(profile):
    stage = dw.STAGES/profile
    raw = (stage/'manifest.json').read_bytes()
    _,m = verify(profile,w.sha(raw),dw)
    _,parent = verify(profile,m['parent_sha256'])
    rom = stage/'romfs'
    base = dk.base_overlay(profile)/'mods'/m['base_mod']/'romfs'
    actors = m['actors']
    assert len(actors)==14 and sum(len(a['variants']) for a in actors)==(16 if profile=='stock' else 48)
    for key in ('asset','placement','btl','trdata','result'):
        path=B.L[key]+('.bin' if key in ('asset','placement') else '')
        assert m['files'][path]['sha256']==parent['files'][path]['sha256']
    assert m['files'][B.NPC_TALK]==parent['files'][B.NPC_TALK] and B.L['talk'] not in m['files']
    prod = (stage/'production-trigger.bin').read_bytes()
    assert w.sha(prod)==m['production_trigger']
    for gate,body in [('qa-open',(rom/B.MAP_TRIGGER).read_bytes()),('production',prod)]:
        rows=dk.trigger.rows(body)
        for i,a in enumerate(actors):
            talk, = [r for r in rows if r['kind']==1 and r['params']==[a['npc']]]
            if i<8:
                key=dk.GYMS[i][0]
                eligible=set(dk.BADGES)-{'FSYS_YMAP_SCENARIO_GYM_CLEAR_'+key.upper()}
                passed=dw.tests.passed(key)
                assert opens(talk,eligible)==(gate=='qa-open')
                assert opens(talk,eligible|{passed}) and not opens(talk,eligible|{passed,dk.role_ids(a['role'])['flag']})
                assert passed in dk.flag_rows((rom/B.L['flags']).read_bytes())[1]
        assert B.build_map_talk(dw.talks(actors,profile,gate),base=(base/B.MAP_TRIGGER).read_bytes())==body
    by_area={}
    transforms=[]
    for key in m['files']:
        if '_placement_npc_spawner_dkl_' not in key or not key.endswith('.trscn') or key.endswith('_0.trscn'):
            continue
        area=key.split(w.SCN+'/')[1].split('/')[0]
        for obj in scene.parse((rom/key).read_bytes())['objects']:
            sp=name(obj)
            B.check_spawner(obj,sp)
            assert sp not in by_area
            _,rot,xyz=pose(obj)
            by_area[sp]=(area,xyz)
            transforms.append((sp,xyz,list(map(math.degrees,rot))))
    assert len(transforms)==14
    t=B.L['transform']+'.bin'
    B.check_transform((base/t).read_bytes(),(rom/t).read_bytes(),transforms)
    coords=dw.placements(du.door_pairs()[1])
    for a,(area,marker,xyz,_) in zip(actors,coords,strict=True):
        spawn_area,point=by_area[a['spawner']]
        assert a['area']==spawn_area==area and marker==a['anchor'] and math.dist(xyz,point)<.0001
        group=area+'_event_battle_area'
        court=a['court']
        path=f'{w.SCN}/{area}/sub_scene/{group}/{court}_/{court}.trscn'
        centre,=[o for o in scene.parse((rom/path).read_bytes())['objects'] if name(o)=='battle_pos_group']
        assert math.dist(xyz,pose(centre)[2])<.0005
    assert [a['area'] for a in actors].count('p1_dmed')==1
    assert [a['area'] for a in actors].count('p1_dl11')==6
    _,_,_,tri=du.geometry('a_pl11')
    for a in actors[8:]:
        x,y,z=a['position']
        assert abs(platforms.surface_y(tri,x,z,y+1)-y)<1
    world,wm=ce.read_w4(w.AREA)
    plan=json.loads(Path(__file__).with_name(f'DW_katy_court_a01{w.TFX}.json' if w.TF6 else 'DW_katy_court_a01.json').read_bytes())
    value=plan['w6t_ingredient']
    if profile=='stock':
        assert value['league_sha256']==w.sha(raw) and value['gym_test_gate']=='qa-open'
    with TemporaryDirectory(dir=w.PRIVATE, prefix='dw-') as tmp:
        data=Path(tmp)
        target=platforms.long_path(data/'mods'/m['base_mod']/'romfs')
        for key in m['files']:
            if key.endswith('.trscn'):
                p=target/key
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes((rom/key).read_bytes())
        if w.TF6:   # W6F: the W6T -tf6 base (W6C -08) supplies the p1_wrld court container under the same mod
            for key in B.court_container_files(w.AREA):
                p=target/key
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes((base/key).read_bytes())
        for rel in m['world_patches']:
            p=data/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            original=(world/rel).read_bytes()
            p.write_bytes(w.patch_root(original) if rel.endswith('.trscn') else original)
        dw.mount_world(stage,m,data)
        platforms.mount(data,m,value['platform_sha256'])
        for area in (w.AREA,*dw.ROOMS):
            if area==w.AREA:
                roots=[data/rel for rel in m['world_patches'] if rel.endswith('.trscn')]
            else:
                roots=[target/k for k in ce.aliases(ce.root_path(area))]
            assert len(roots)==2 and roots[0].read_bytes()==roots[1].read_bytes()
            deps=scene.parse(roots[0].read_bytes())['deps']
            if area!='p1_dl02':
                group=area+'_event_battle_area'
                assert f'../{area}/sub_scene/{group}_/{group}.trscn' in deps
            assert (target/ce.leaf_path(area)).is_file()
            for dep in deps:
                if area==w.AREA and not any(tag in dep for tag in ('dw_platforms','event_battle_area','ce_gimmick')):
                    continue
                key=posixpath.normpath(posixpath.join(posixpath.dirname(ce.root_path(area)),dep))
                assert (target/key).is_file(),key
    print(profile,'14 court and transform registrations, both gates, room floors and private mount passed')


if __name__=='__main__':
    check(w.PROFILE)
