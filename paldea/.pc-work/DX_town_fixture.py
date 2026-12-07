"""Readback fixtures for DX scene, table, resource and mounted-root composition. No native job."""
from collections import Counter
import json
import os
from pathlib import Path
import tempfile

import DX_town_pokemon as dx

dt = dx.dt


def table(path, raw):
    schema = dt.za.Schema(dt.za._za(path+'.bfbs'))
    return [r for g in schema.decode(raw)['values'] for r in g['root']]


def composition(root, manifest, dm, wild):
    area = dt.AREA
    root_path = f'{dt.za.SCN}/{area}_/{area}.trscn'
    numbered = root_path.removesuffix('.trscn')+'_0.trscn'
    stock = dt.layers.scene_bytes(area,[],[])
    human_link = dm['areas'][area]['link']
    human_root = dt.patch_root(stock,area,human_link)
    files = []
    with tempfile.TemporaryDirectory(dir=dx.ROOT,prefix='dx-compose-') as tmp:
        temp = Path(tmp)
        data = temp/'qa'
        sealed = temp/'source'
        sealed.write_bytes(human_root)
        for path in (root_path,numbered):
            rel = 'mods/world/romfs/'+path
            target = dt.target(data,rel)
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(sealed,target)
            files.append(dict(logical_path=path,relative_file=rel))
        for name in ('placement','transform'):
            p = dt.za.L[name]+'.bin'
            old = dt.checked(dt.release_dir(dx.DT_RELEASE)/area,p,manifest['bases'][p])
            dt.put_bytes(data/'mods/dt-town-npcs/romfs',p,old)
        dx.mount_files(data,dict(scene=root_path,files=files),dm,root,manifest,area,wild)
        assert sealed.read_bytes()==human_root
        for r in files:
            scene = dt.sw.parse(dt.target(data,r['relative_file']).read_bytes())
            assert scene['objects'][:2]==dt.sw.parse(human_root)['objects']
            assert scene['deps']==[human_link,manifest['areas'][area]['link']]+([dx.compass.ZONE_LINK] if wild else [])
        for name in ('placement','transform'):
            p = dt.za.L[name]+'.bin'
            dt.checked(data/'mods/dt-town-npcs/romfs',p,manifest['tables'][p])
            assert not dt.target(data/'mods/dx-town-pokemon/romfs',p).exists()
        for p,h in manifest['wild'].items():
            f = dt.target(data/'mods/dx-town-pokemon/romfs',p)
            assert f.exists()==wild
            if wild:
                assert dt.digest(f.read_bytes())==h


def fixture(label=dx.DEFAULT):
    root,m,rows,plan = dx.check(label)
    raw_rows,sources = dx.holders.census()
    assert m['sources']==sources
    assert [r['id'] for r in raw_rows]==[r['id'] for r in rows]
    placed = [r for r in rows if r['kind']=='companion' and 'reason' not in r]
    props = [r for r in rows if r['kind']=='prop']
    barriers = [r for r in rows if r['kind']=='barrier']
    if dx.holders.SOURCE.game is None:
        assert (sum(r['kind']=='companion' for r in rows),len(props),len(barriers))==(252,17,79)
        pending = [(r['dev'],r['form']) for r in rows if r['kind']=='companion' and 'reason' in r]
        assert pending==([(128,1)] if m['models']['version']=='02' else [])
        assert sum(len(r['riders']) for r in props)==8
    data = table(dx.POKEMON,dt.checked(root/'tables',dx.POKEMON+'.bin',m['tables'][dx.POKEMON+'.bin']))
    keys = {r['id']:(r['devNo'],r['formNo'],r['sex']) for r in data if r['id'].startswith('dx_pet_')}
    def read_table(key):
        p = dt.za.L[key]
        return table(p,dt.checked(root/'tables',p+'.bin',m['tables'][p+'.bin']))
    placement = read_table('placement')
    actors = {r['id']:r for r in placement if r['id'].startswith('npc_dx_')}
    assert set(actors)=={r['id'] for r in placed}
    if not dx.holders.SOURCE.game:
        assert sum(r['id'].startswith('npc_dt_') for r in placement)==825
    humans = {r['id'] for r in placement if r['id'].startswith('npc_dt_')}
    assert all(h['id'] in humans for r in props for h in r['riders'])
    transforms = Counter(r['Name'] for r in read_table('transform') if r['Name'].startswith('spawner_dx_'))
    assert transforms=={r['spawner']:9 for r in placed}
    for r in placed:
        actor = actors[r['id']]
        assert actor['assetId'] is None and keys[actor['encountId']]==(r['slot'],r['target_form'],r['sex'])
        condition, = actor['appearingConditionList']
        info, = condition['spawnerObjectInfoList']
        assert condition['element'][0]['param'][0]['condition']=='force_condition'
        assert info['objectName']==r['spawner'] and info['createScenePath']==dt.za.HOLDER
        assert not info['aiInfo']['actionId'] and not info['aiInfo']['homerange'] and not info['zoneInfo']
    by_name = {r['spawner']:r for r in placed}
    scene_names, model_paths = set(), []
    for area, spec in m['areas'].items():
        for p,h in spec['files'].items():
            if p.endswith('_0.trscn'):
                continue
            raw = dt.checked(root/area,p,h)
            assert spec['files'][p.removesuffix('.trscn')+'_0.trscn']==h
            scene = dt.sw.parse(raw)
            if scene['label'].endswith('_dx_towns'):
                for link in scene['deps']:
                    assert p.rsplit('/',2)[0]+'/'+link.removeprefix('../') in spec['files']
                continue
            for obj in scene['objects']:
                if obj['type']=='trinity_ObjectTemplate':
                    name = dt.pose.name(obj)
                    dt.za.check_spawner(obj,name)
                    assert name not in scene_names and by_name[name]['xyz']==dt.pose.pose(obj)[2]
                    scene_names.add(name)
                else:
                    model, = [v for v in dt.towns._strings(obj) if v.endswith('.trmdl')]
                    model_paths.append(model)
    assert scene_names==set(by_name)
    assert Counter(model_paths)==Counter('dx/'+p for r in props for p in r['models'])
    assert set(model_paths)<=set(m['props'])
    if plan:
        _,admit,_,_ = dx.model_plan(m['models']['version'])
        rebuilt = dx.compass.project(dx.holders.SOURCE,admit)
        assert json.loads(json.dumps(rebuilt))==plan
        w=plan['w5']
        names={r['Name'] for r in w['transform']}
        assert names=={o['objectName'] for s in w['spawner'] for o in s['appearanceSpawnerObjectInfoList']}
        assert names=={f"spn_dx_{r['ordinal']:014}" for r in plan['points'] if r['pool']}
        assert all(not key.startswith('dx_pet_') for key in (r['id'] for r in w['encount']))
        if dx.holders.SOURCE.game is None:
            assert len(names)==180 and plan['counts']['t04']==[1,1] and plan['counts']['t07']==[0,0]
            assert not any(plan['t07_aliases'].values())
            assert [x['SymbolPokemon'] for x in plan['exclusions']['pokemoncenter']]==[True,False]
        for key in ('encount','transform','spawner'):
            p = dx.compass.ao.LOGICAL[key]
            decoded = table(p.removesuffix('.bin'),dt.checked(root/'wild',p,m['wild'][p]))
            id_field = 'Name' if key=='transform' else 'id'
            tail = {r[id_field] for r in decoded if '_dx_' in r[id_field]}
            assert tail=={r[id_field] for r in w[key]}
    dm = json.loads((dt.release_dir(dx.DT_RELEASE)/'manifest.json').read_bytes())
    composition(root,m,dm,False)
    if plan:
        composition(root,m,dm,True)
    print(f'Passed DX fixtures for {len(placed)} companions, {len(props)} props, {len(barriers)} source blockers'
          f' and {len(plan["points"]) if plan else 0} Compass points.')


if __name__=='__main__':
    import sys
    fixture(*sys.argv[1:])

