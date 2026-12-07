"""Stage or check the DX layer on D:. Only --run enters the lead's private QA runner."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
import tempfile

import DI_form_slots as forms
import DT_town_npcs as dt
import DX_compass as compass
import DX_holders as holders
import W5D_build_spawns as w5
from W4_streamed_world import root_scene
from W9_flat_write import encode

ROOT = holders.SOURCE.workspace(dt.za.PRIVATE / 'chatgpt/DX')
DT_RELEASE = 'dt-combined-a01'
POKEMON = 'world/ik_data/field/pokemon/pokemon_data/pokemon_data/pokemon_data_array'
DEFAULT = 'dx-towns-a01'


def destination(label):
    if not re.fullmatch(r'dx-[a-z0-9-]{1,40}', label):
        raise ValueError('Invalid DX release name')
    return ROOT / label


def json_file(root, name, value):
    return dt.put_bytes(root, name+'.json', json.dumps(value, sort_keys=True).encode())


def model_plan(version):
    base = w5.w12_inputs()
    exact = forms.planned(holders.SOURCE.identity())
    baseline = w5.admission(base['remap'], base['catalog_forms'], base['remap_forms'])
    planned = exact.apply(baseline)
    # DI verifies the eventual -03b seal against this exact plan before a native mount.
    def admit(dev, form):
        slot, target, refusal = planned(dev,form)
        if not refusal and version=='02' and baseline(dev,form)!=(slot,target,None):
            refusal = 'requires sealed W12 -03b exact form'
        return slot, target, refusal
    behavior = json.loads(forms.verified(forms.V6/'W16-behavior-table.json', forms.TABLE_SHA))['table']
    def wild(dev, form):
        slot, target, refusal = admit(dev, form)
        if not refusal and f'{slot:04}_{target:02}_00' not in exact.wild_stems:
            refusal = 'missing W16 wild record'
        return slot, target, refusal
    return admit, wild, behavior, dict(version=version, baseline=base['receipts'], forms=exact.receipt)


def scene_files(area, rows):
    stock = dt.layers.stock()
    _, donor = dt.za.spawner_donor()
    by_town = defaultdict(list)
    for row in rows:
        by_town[row['town']].append(row)
    files, groups, links, transforms = {}, [], [], []
    for town, group in sorted(by_town.items()):
        name = f'{area}_dx_{town}'
        objects, spawners = [], []
        for row in group:
            if row['kind']=='companion':
                obj = dt.za.spawner_clone(donor,row['spawner'],row['xyz'],row['spawner'],row['rot'])
                spawners.append(obj)
                objects.append(obj)
            else:
                for k, model in enumerate(row['models']):
                    label = 'dxp_'+row['id'][-13:]+f'{k:02}'
                    obj, = dt.layers.carrier_objects('dx/'+model, label, row['xyz'])
                    dt.pose.set_pose(obj,rotation=row['rot'])
                    dt.za._new_ids(obj,label)
                    objects.append(obj)
        transforms.extend(dt.za.transform_rows([dict(objects=spawners)]))
        plain, numbered, _ = dt.layers.resident_names(area, name)
        # The container and leaf folders are siblings under sub_scene.
        sibling = '../'+name+'_/'+name+'.trscn'
        files[plain] = files[numbered] = dt.layers.scene_bytes(name,objects)
        bounds = [(min(axis),max(axis)) for axis in zip(*(r['xyz'] for r in group))]
        centre = [(a+b)/2 for a,b in bounds]
        half = [(b-a)/2 for a,b in bounds]
        volume = dt.sw.area_payload(stock['area']['payload'],centre,[v+95 for v in half],[v+115 for v in half])
        box = dict(stock['area'],payload=volume,children=[],id=dt.sw.object_id(name,'area'))
        groups.append(dict(stock['group'],children=[box,dt.sw.subscene(sibling,'Streaming')],id=dt.sw.object_id(name,'stream')))
        links.append(sibling)
    name = area+'_dx_towns'
    plain, numbered, link = dt.layers.resident_names(area,name)
    files[plain] = files[numbered] = dt.layers.scene_bytes(name,groups,links)
    return files, link, transforms


def tables(rows, transforms, dt_root, dt_info):
    pk_schema = dt.za.Schema(dt.za._za(POKEMON+'.bfbs'))
    pk_base = dt.za._za(POKEMON+'.bin')
    pk = pk_schema.decode(pk_base)
    carrier, = [g['root'] for g in pk['values'] if any(r['id']=='npc_pokemon_001' for r in g['root'])]
    donor, = [r for r in carrier if r['id']=='npc_pokemon_001']
    keys = {r['id'] for g in pk['values'] for r in g['root']}
    for slot, form, sex in sorted({(r['slot'],r['target_form'],r['sex']) for r in rows}):
        key = f'dx_pet_{slot}_{form}_{sex}'
        if key in keys:
            raise ValueError('DX Pokémon data key collision')
        carrier.append(dict(donor, id=key, devNo=slot, formNo=form, sex=sex))
    body = encode(pk_schema,pk)
    if pk_schema.decode(body)!=pk:
        raise ValueError('Pokémon data table readback failed')
    files, bases = {POKEMON+'.bin':body}, {POKEMON+'.bin':dt.digest(pk_base)}
    def add(v):
        all_rows = [r for g in v['values'] for r in g['root']]
        original, = [r for r in all_rows if r['id']=='main_Kaenjishi']
        if original['assetId'] is not None or original['encountId']!='npc_pokemon_668_m':
            raise ValueError('Lumiose companion donor changed')
        force, = [r for r in all_rows if r['id']==dt.za.PLACEMENT_DONOR]
        condition, = force['appearingConditionList']
        group, = [g['root'] for g in v['values'] if any(r['id']=='npc_driver_A01_r03_003' for r in g['root'])]
        existing = {r['id'] for r in all_rows}
        for row in rows:
            if row['id'] in existing:
                raise ValueError('Duplicate NPC placement')
            existing.add(row['id'])
            new = deepcopy(original)
            c, = new['appearingConditionList']
            obj, = c['spawnerObjectInfoList']
            if obj['createScenePath']!=dt.za.HOLDER or obj['aiInfo']['actionId'] or obj['aiInfo']['homerange']:
                raise ValueError('Companion donor is no longer a standing holder')
            new.update(id=row['id'], encountId=f"dx_pet_{row['slot']}_{row['target_form']}_{row['sex']}")
            c.update(id='id_0',element=condition['element'],dayNightFlag=condition['dayNightFlag'])
            obj['objectName'] = row['spawner']
            group.append(new)
        return len(rows)
    for key in ('placement','transform'):
        p = dt.za.L[key]+'.bin'
        base = dt.checked(dt_root,p,dt_info['files'][p])
        files[p] = (dt.za._schema_append(key,add,base=base) if key=='placement'
                    else dt.za.build_transform(transforms,base=base))[0]
        bases[p] = dt.digest(base)
    return files,bases


def stage(label, version, *, include_compass=True):
    dest = destination(label)
    if dest.exists():
        raise FileExistsError(dest)
    rows,sources = holders.census()
    admit,wild_admit,behavior,models = model_plan(version)
    for r in rows:
        if r['kind']=='companion':
            r['slot'], r['target_form'], reason = admit(r['dev'],r['form'])
            b = behavior.get(forms.key_of((r['slot'],r['target_form'])))
            if not b or reason:
                r['reason'] = reason or 'W16 v6 key missing'
            else:
                r['behavior'] = {k:b[k] for k in ('source','temperament','locomotion')}
        if r['scale']!=[1,1,1]:
            raise ValueError('Unexpected nonunit holder scale')
    companions = [r for r in rows if r['kind']=='companion' and 'reason' not in r]
    placed = [r for r in rows if 'reason' not in r]
    old = dt.release_dir(DT_RELEASE)
    old_manifest = json.loads((old/'manifest.json').read_bytes())
    if old_manifest['source']!=holders.SOURCE.identity():
        raise ValueError('DT source differs')
    humans = {r['id']:r for r in json.loads(dt.checked(old,'placements.json',old_manifest['placements']))}
    for r in rows:
        for rider in r.get('riders',[]):
            h = humans[rider['id']]
            if h['name']!=r['name'] or list(rider['xyz'])!=h['xyz']:
                raise ValueError('DT rider mismatch')
    ROOT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='dx-building-') as temp:
        work = Path(temp)/'layer'
        m = dict(source=holders.SOURCE.identity(),models=models,sources=sources,dt_release=DT_RELEASE,
                 dt_manifest=dt.digest((old/'manifest.json').read_bytes()),areas={},native_verified=False)
        transforms = []
        for area in sorted({r['area'] for r in placed}):
            files,link,poses = scene_files(area,[r for r in placed if r['area']==area])
            transforms.extend(poses)
            m['areas'][area] = dict(link=link,files={p:dt.put_bytes(work/area,p,b) for p,b in files.items()})
        assets = holders.model_files({p for r in rows for p in r.get('models',[])})
        m['props'] = {'dx/'+p:dt.put_bytes(work/'props','dx/'+p,b) for p,b in assets.items()}
        files,bases = tables(companions,transforms,old/dt.AREA,old_manifest['areas'][dt.AREA])
        m['tables'] = {p:dt.put_bytes(work/'tables',p,b) for p,b in files.items()}
        m['bases'] = bases
        plan = compass.project(holders.SOURCE,wild_admit) if include_compass else None
        files, bases = compass.native_files(plan) if plan else ({},{})
        m['wild'] = {p:dt.put_bytes(work/'wild',p,b) for p,b in files.items()}
        m['wild_bases'] = bases
        m['compass'] = json_file(work,'compass',plan)
        m['holders'] = json_file(work,'holders',rows)
        json_file(work,'manifest',m)
        work.rename(dest)
    return m


def check(label):
    root = destination(label)
    m = json.loads((root/'manifest.json').read_bytes())
    if m['source']!=holders.SOURCE.identity() or dt.digest((dt.release_dir(DT_RELEASE)/'manifest.json').read_bytes())!=m['dt_manifest']:
        raise ValueError('DX stage has different input sources')
    for folder, files in [(a, s['files']) for a,s in m['areas'].items()]+[(k,m[k]) for k in ('props','tables','wild')]:
        for p,h in files.items():
            dt.checked(root/folder,p,h)
    rows = json.loads(dt.checked(root,'holders.json',m['holders']))
    plan = json.loads(dt.checked(root,'compass.json',m['compass']))
    return root,m,rows,plan


def preflight(value):
    # DT checks W4Town or the designated DR world before mounting into a fresh QA copy.
    dt_value = dict(value, release=DT_RELEASE, require_holders=[])
    world,dm = dt.prerequisites(dt_value)
    root,m,rows,plan = check(value['release'])
    if m['models']['version']=='03b':
        exact = forms.planned(holders.SOURCE.identity())
        if exact.receipt!=m['models']['forms']:
            raise ValueError('DX -03b model plan differs')
        exact.sealed()
    if value.get('compass_candidates'):
        if value['area']!=dt.AREA or not plan:
            raise ValueError('DX Compass requires a Paldea release containing the wild zone')
        if plan['compass']!=compass.compass(holders.SOURCE).identity():
            raise ValueError('DX wild layer belongs to a different Compass revision')
    for name in value.get('require_holders',[]):
        if not any(r['name']==name and r['area']==value['area'] and r['town']==value['town'] and 'reason' not in r for r in rows):
            raise ValueError(f'Missing DX witness {name}')
    return dt_value,world,dm,root,m


def mount(value,data):
    from W12_mount import mount as mount_w12
    dt_value,world,dm,root,m = preflight(value)
    data = Path(data)
    if data.resolve().drive.upper()!='D:':
        raise ValueError('DX requires a private QA data copy on D:')
    area = value['area']
    report = dt.mount(dt_value,data)
    if m['models']['version']=='03b':
        forms.mount(data,m['models']['forms'])
    else:
        mount_w12(data,('w12-sv-pokemon-02',),{'w12-sv-pokemon-02':'w12-sv-pokemon'})
        exact = forms.planned(holders.SOURCE.identity())
        if exact.receipt!=m['models']['forms'] or w5.w12_inputs()['receipts']!=m['models']['baseline']:
            raise ValueError('W12/W16 model input differs')
        for r in exact.manifest['files']:
            dt.put_bytes(data,r['relative_file'],forms.verified(forms.V6/r['relative_file'],r['sha256']))
    mount_files(data,world,dm,root,m,area,value.get('compass_candidates',False))
    return dict(report,dx_release=value['release'],dx_compass_candidates=bool(value.get('compass_candidates')))


def mount_files(data,world,dm,root,m,area,with_wild):
    from DN_terarium import atomic_file
    info = m['areas'][area]
    romfs = data/'mods/dx-town-pokemon/romfs'
    w4 = {r['logical_path']:r for r in world['files']}
    dt_files = dm['areas'][area]['files']
    links = [info['link']]
    selected = [(area,info['files']),('tables',m['tables'])]
    if area==dt.AREA:
        selected.append(('props',m['props']))
    if with_wild:
        links.append(compass.ZONE_LINK)
        selected.append(('wild',m['wild']))
    for folder, files in selected:
        for p,h in files.items():
            body = dt.checked(root/folder,p,h)
            expected = m['bases'].get(p) or m['wild_bases'].get(p)
            if p in w4 or p in dt_files:
                dst = (dt.target(data,w4[p]['relative_file']) if p in w4
                       else dt.target(data/'mods/dt-town-npcs/romfs',p))
                if dt.digest(dst.read_bytes())!=expected:
                    raise ValueError(f'Conflicting mounted file {p}')
                atomic_file(dst,body)
            else:
                dt.put_bytes(romfs,p,body)
    for p in (world['scene'],world['scene'].removesuffix('.trscn')+'_0.trscn'):
        path = dt.target(data,w4[p]['relative_file'])
        raw = path.read_bytes()
        scene = dt.sw.parse(raw)
        if dm['areas'][area]['link'] not in scene['deps'] or set(links)&set(scene['deps']):
            raise ValueError('Missing DT or repeated root link')
        atomic_file(path,root_scene(raw,links))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--stage')
    mode.add_argument('--check')
    mode.add_argument('--run',type=Path)
    parser.add_argument('--models',choices=('02','03b'),default='02')
    parser.add_argument('--ambient-only',action='store_true',help='stage companions and props independently of Compass')
    args = parser.parse_args()
    if args.run:
        value = json.loads(args.run.read_bytes())['dx_town_ingredient']
        preflight(value)
        import run_unified_za_qa as qa
        qa.LAYERS['dx_town_ingredient']='DX_town_pokemon'
        return qa.main(args.run)
    if args.stage:
        stage(args.stage,args.models,include_compass=not args.ambient_only)
    root,m,rows,plan = check(args.stage or args.check)
    print(root,dict(Counter(r['kind'] for r in rows)),plan['counts'] if plan else {})


if __name__=='__main__':
    raise SystemExit(main())

